"""Balance engine: EHF sync, payment allocation, DPD, discipline class."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from ehf.models import Counterparty, Document
from ehf.seed import ensure_seed as ensure_ehf_seed

from .models import (
    SIDE_CREDIT,
    SIDE_DEBIT,
    BankLine,
    BankStatement,
    Contract,
    CounterpartyPhone,
    Invoice,
    ReconProfile,
    TaxDocument,
    TaxType,
)

ZERO = Decimal('0')
DEFAULT_TERM = 10
TAX_TYPES = [
    ('QQS', '1'),
    ('Foyda solig‘i', '2'),
    ('Aylanmadan olinadigan soliq', '3'),
    ('JShDS', '4'),
    ('Ijtimoiy soliq', '5'),
    ('Mol-mulk solig‘i', '6'),
    ('Yer solig‘i', '7'),
    ('Suv resurslaridan foydalanganlik uchun soliq', '8'),
]
EHF_COUNTED = (Document.ST_SIGNED, Document.ST_WAIT_PARTNER)


def money(value) -> Decimal:
    if value in (None, ''):
        return ZERO
    if isinstance(value, Decimal):
        return value
    text = str(value).replace('\u00a0', '').replace(' ', '').replace(',', '.')
    try:
        return Decimal(text)
    except Exception:
        return ZERO


def som(value) -> str:
    amount = money(value)
    sign = '-' if amount < 0 else ''
    return sign + f'{abs(amount):,.0f}'.replace(',', ' ')


def ensure_tax_types():
    for name, code in TAX_TYPES:
        TaxType.objects.get_or_create(code=code, defaults={'name': name})


def profile_for(counterparty: Counterparty) -> ReconProfile:
    profile, created = ReconProfile.objects.get_or_create(counterparty=counterparty)
    if created and counterparty.phone:
        CounterpartyPhone.objects.create(profile=profile, number=counterparty.phone, is_primary=True)
    return profile


def sync_counterparties():
    """Every EHF counterparty gets a reconciliation profile."""
    ensure_ehf_seed()
    known = set(ReconProfile.objects.values_list('counterparty_id', flat=True))
    for cp in Counterparty.objects.exclude(pk__in=known):
        profile_for(cp)


def sync_ehf():
    """Signed EHF documents become invoices. Outgoing = Debitor, incoming = Kreditor."""
    docs = Document.objects.filter(
        status__in=EHF_COUNTED, is_draft=False, doc_date__isnull=False,
    ).select_related('counterparty')
    linked = {inv.ehf_document_id: inv for inv in Invoice.objects.filter(ehf_document__isnull=False)}
    for doc in docs:
        cp = doc.counterparty
        if cp is None and doc.stir:
            cp = Counterparty.objects.filter(stir=doc.stir).first()
        if cp is None:
            continue
        side = SIDE_DEBIT if doc.direction == Document.DIR_OUT else SIDE_CREDIT
        contract = None
        if doc.contract_number:
            contract, _ = Contract.objects.get_or_create(
                counterparty=cp, number=doc.contract_number,
                defaults={'date': doc.contract_date, 'amount': ZERO},
            )
        inv = linked.get(doc.pk)
        if inv is None:
            if Invoice.objects.filter(counterparty=cp, number=doc.number, side=side).exists():
                continue
            Invoice.objects.create(
                counterparty=cp, contract=contract, side=side, number=doc.number or f'EHF-{doc.pk}',
                date=doc.doc_date, amount=doc.amount_with_vat, ehf_document=doc,
            )
        else:
            changed = []
            for field, value in (('amount', doc.amount_with_vat), ('date', doc.doc_date), ('contract', contract)):
                if getattr(inv, field) != value:
                    setattr(inv, field, value)
                    changed.append(field)
            if changed:
                inv.save(update_fields=changed)
    stale = Invoice.objects.filter(ehf_document__isnull=False).exclude(ehf_document__status__in=EHF_COUNTED)
    stale.delete()


def prepare():
    ensure_tax_types()
    sync_counterparties()
    sync_ehf()


def statement_until():
    last = BankStatement.objects.order_by('-period_to').first()
    return last.period_to if last else None


def due_of(invoice: Invoice):
    if invoice.due_date:
        return invoice.due_date
    term = invoice.contract.payment_term_days if invoice.contract else DEFAULT_TERM
    return invoice.date + timedelta(days=term or DEFAULT_TERM)


def dpd_of(balance, due, on_date) -> int:
    if balance <= 0 or due is None or on_date <= due:
        return 0
    return (on_date - due).days


def discipline(dpd: int) -> str:
    if dpd <= 0:
        return 'A'
    if dpd <= 7:
        return 'B'
    if dpd <= 30:
        return 'C'
    return 'D'


def allocate(on_date):
    """Pay invoices from bank lines up to on_date and the statement date.

    Returns (paid_by_invoice, advance_by_counterparty_side, paid_by_tax_document).
    """
    until = statement_until()
    cutoff = min(on_date, until) if until else on_date
    invoices = list(
        Invoice.objects.filter(date__lte=on_date).select_related('contract', 'counterparty').order_by('date', 'id')
    )
    paid = {inv.pk: money(inv.paid_before) for inv in invoices}
    by_party = defaultdict(list)
    for inv in invoices:
        by_party[(inv.counterparty_id, inv.side)].append(inv)
    stir_map = dict(Counterparty.objects.values_list('stir', 'id'))
    advances = defaultdict(lambda: ZERO)

    tax_docs = list(TaxDocument.objects.filter(date__lte=on_date).select_related('tax_type').order_by('date', 'id'))
    tax_paid = {doc.pk: money(doc.paid_before) for doc in tax_docs}
    tax_by_code = defaultdict(list)
    for doc in tax_docs:
        tax_by_code[doc.tax_type.code].append(doc)
        tax_by_code[doc.tax_type.name.lower()].append(doc)

    lines = BankLine.objects.filter(date__lte=cutoff).order_by('date', 'id')
    for line in lines:
        amount = money(line.amount)
        if amount <= 0:
            continue
        if line.tax_code and not line.stir:
            docs = tax_by_code.get(line.tax_code, [])
            for doc in docs:
                room = money(doc.assessed) - tax_paid[doc.pk]
                if room <= 0:
                    continue
                take = min(room, amount)
                tax_paid[doc.pk] += take
                amount -= take
                if amount <= 0:
                    break
            if amount > 0 and docs:
                tax_paid[docs[-1].pk] += amount
            continue
        cp_id = stir_map.get(line.stir)
        if not cp_id:
            continue
        pool = by_party.get((cp_id, line.side), [])
        ordered = []
        if line.invoice_number:
            ordered += [i for i in pool if i.number == line.invoice_number]
        if line.contract_number:
            ordered += [i for i in pool if i.contract and i.contract.number == line.contract_number and i not in ordered]
        ordered += [i for i in pool if i not in ordered]
        for inv in ordered:
            room = money(inv.amount) - paid[inv.pk]
            if room <= 0:
                continue
            take = min(room, amount)
            paid[inv.pk] += take
            amount -= take
            if amount <= 0:
                break
        if amount > 0:
            advances[(cp_id, line.side)] += amount
    return paid, advances, tax_paid


def invoice_rows(on_date, paid=None):
    if paid is None:
        paid = allocate(on_date)[0]
    rows = []
    qs = Invoice.objects.filter(date__lte=on_date).select_related('contract', 'counterparty')
    for inv in qs:
        amount = money(inv.amount)
        paid_amount = paid.get(inv.pk, money(inv.paid_before))
        balance = amount - paid_amount
        due = due_of(inv)
        rows.append({
            'obj': inv, 'amount': amount, 'paid': paid_amount, 'balance': balance,
            'due': due, 'dpd': dpd_of(balance, due, on_date),
        })
    return rows


def contract_is_active(contract, today):
    return contract.is_active(today)


def counterparty_summaries(today):
    """Per counterparty: active flag, contract counts, max DPD today, class."""
    paid = allocate(today)[0]
    rows = invoice_rows(today, paid)
    dpd_by_cp = defaultdict(int)
    for row in rows:
        dpd_by_cp[row['obj'].counterparty_id] = max(dpd_by_cp[row['obj'].counterparty_id], row['dpd'])
    out = {}
    for contract in Contract.objects.all():
        item = out.setdefault(contract.counterparty_id, {'active': 0, 'inactive': 0})
        item['active' if contract.is_active(today) else 'inactive'] += 1
    for cp_id, item in out.items():
        item['dpd'] = dpd_by_cp.get(cp_id, 0)
    for cp_id, dpd in dpd_by_cp.items():
        out.setdefault(cp_id, {'active': 0, 'inactive': 0, 'dpd': dpd})
    for item in out.values():
        item.setdefault('dpd', 0)
        item['klass'] = discipline(item['dpd'])
        item['is_active'] = item['active'] > 0 or (item['active'] == 0 and item['inactive'] == 0)
    return out


def registry_rows(on_date):
    """Debts registry rows: one per subject and side with balance > 0."""
    paid, advances, tax_paid = allocate(on_date)
    rows = invoice_rows(on_date, paid)
    groups = {}
    for row in rows:
        if row['balance'] <= 0:
            continue
        inv = row['obj']
        key = ('cp', inv.counterparty_id, inv.side)
        item = groups.setdefault(key, {'balance': ZERO, 'contracts': set(), 'dpd': 0})
        item['balance'] += row['balance']
        item['contracts'].add(inv.contract_id or f'none-{inv.pk}')
        item['dpd'] = max(item['dpd'], row['dpd'])
    # Opening contract balances without an invoice are stored as invoices with number '' — already included.
    result = []
    cps = {cp.pk: cp for cp in Counterparty.objects.filter(pk__in={k[1] for k in groups})}
    profiles = {p.counterparty_id: p for p in ReconProfile.objects.filter(counterparty_id__in=cps)}
    for (kind, cp_id, side), item in groups.items():
        cp = cps[cp_id]
        profile = profiles.get(cp_id)
        result.append({
            'kind': 'cp', 'pk': cp_id, 'side': side, 'name': cp.name,
            'code': (profile.id_label if profile else cp.stir) or cp.stir,
            'count': len(item['contracts']), 'balance': item['balance'], 'dpd': item['dpd'],
        })
    tax_groups = {}
    for doc in TaxDocument.objects.filter(date__lte=on_date).select_related('tax_type'):
        assessed = money(doc.assessed)
        paid_amount = tax_paid.get(doc.pk, money(doc.paid_before))
        diff = assessed - paid_amount
        if diff == 0:
            continue
        side = SIDE_CREDIT if diff > 0 else SIDE_DEBIT
        key = (doc.tax_type_id, side)
        item = tax_groups.setdefault(key, {'balance': ZERO, 'count': 0, 'tax': doc.tax_type})
        item['balance'] += abs(diff)
        item['count'] += 1
    for (tax_id, side), item in tax_groups.items():
        result.append({
            'kind': 'tax', 'pk': tax_id, 'side': side, 'name': item['tax'].name, 'code': item['tax'].code,
            'count': item['count'], 'balance': item['balance'], 'dpd': 0,
        })
    result.sort(key=lambda r: (0 if r['kind'] == 'cp' else 1, 0 if r['side'] == SIDE_DEBIT else 1, r['name'].lower()))
    return result


def tax_document_rows(tax_type, on_date, tax_paid=None):
    if tax_paid is None:
        tax_paid = allocate(on_date)[2]
    out = []
    for doc in tax_type.documents.filter(date__lte=on_date):
        assessed = money(doc.assessed)
        paid_amount = tax_paid.get(doc.pk, money(doc.paid_before))
        out.append({'obj': doc, 'assessed': assessed, 'paid': paid_amount, 'diff': assessed - paid_amount})
    return out


def operations_for_pdf(counterparty, side, on_date):
    paid = allocate(on_date)[0]
    ops = []
    for row in invoice_rows(on_date, paid):
        inv = row['obj']
        if inv.counterparty_id != counterparty.pk or inv.side != side:
            continue
        ops.append((inv.date, inv.number, row['amount'], ZERO))
    until = statement_until()
    cutoff = min(on_date, until) if until else on_date
    lines = BankLine.objects.filter(stir=counterparty.stir, date__lte=cutoff)
    for line in lines:
        if line.side != side:
            continue
        ops.append((line.date, line.doc_number or '—', ZERO, money(line.amount)))
    ops.sort(key=lambda item: item[0])
    return ops


def search_q(text):
    return Q(counterparty__name__icontains=text) | Q(counterparty__stir__icontains=text)


def today():
    return timezone.localdate()
