"""Solishtirma dalolatnoma pages and actions."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from core.i18n_labels import resolve_lang
from ehf.models import Counterparty
from organization.views import BANK_ACCOUNTS, ORG_DATA

from .access import guest_stop, is_guest
from .excel_io import (
    BANK_HEADERS,
    DIRECTORY_HEADERS,
    PARTY_HEADERS,
    TAX_HEADERS,
    parse_date,
    read_rows,
    text,
    workbook_bytes,
)
from .labels import labels_for
from .models import (
    SIDE_CREDIT,
    SIDE_DEBIT,
    BankLine,
    BankStatement,
    Contract,
    CounterpartyPhone,
    Invoice,
    OpeningBatch,
    ReconProfile,
    TaxDocument,
    TaxType,
)
from .pdfs import akt_sverka_pdf
from .seed import ensure_recon_seed
from .services import (
    ZERO,
    allocate,
    counterparty_summaries,
    discipline,
    dpd_of,
    due_of,
    invoice_rows,
    money,
    prepare,
    profile_for,
    registry_rows,
    som,
    statement_until,
    tax_document_rows,
)

TABS = [
    ('debts', 'tab_debts', 'recon_debts'),
    ('parties', 'tab_parties', 'recon_parties'),
]
KINDS = ['Yuridik shaxs', 'YaTT', 'Jismoniy shaxs']
CONTRACT_KINDS = ['Tovar yetkazib berish', 'Xizmat ko‘rsatish', 'Ish bajarish']
CURRENCIES = ['UZS', 'USD', 'EUR', 'RUB']
DOC_KINDS = [TaxDocument.KIND_REPORT, TaxDocument.KIND_RECALC]
COUNTRIES = ['O‘zbekiston', 'Germaniya', 'Rossiya', 'Qozog‘iston', 'Xitoy', 'Turkiya', 'Boshqa']


def _labels(request):
    return labels_for(resolve_lang(request))


def _guard(request, target='recon_debts'):
    return guest_stop(request, reverse(target))


def _shell(request, tab):
    prepare()
    ensure_recon_seed()
    labels = _labels(request)
    tabs = [{'key': key, 'label': labels[label], 'url': reverse(name), 'active': key == tab} for key, label, name in TABS]
    return {'r': labels, 'rc_tabs': tabs, 'rc_guest': is_guest(request)}


def _parse_date(value, default=None):
    if not value:
        return default
    for fmt in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.strptime(value.strip()[:10], fmt).date()
        except ValueError:
            continue
    return default


def _selected_date(request):
    raw = request.GET.get('date')
    if raw:
        chosen = _parse_date(raw)
        if chosen:
            request.session['recon_date'] = chosen.isoformat()
            return chosen
    saved = request.session.get('recon_date')
    if saved:
        return _parse_date(saved, timezone.localdate())
    return timezone.localdate()


def _status_line(labels, detail=False):
    until = statement_until()
    if not until:
        return labels['bank_none']
    key = 'bank_loaded_next' if detail else 'bank_loaded'
    line = labels[key].format(date=until.strftime('%d.%m.%Y'))
    return f'{line} {labels["ehf_tax_counted"]}' if not detail else line


def _xlsx(name, data):
    response = HttpResponse(data, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{name}"'
    return response


def _side(request):
    side = request.GET.get('side') or request.POST.get('side') or SIDE_DEBIT
    return side if side in (SIDE_DEBIT, SIDE_CREDIT) else SIDE_DEBIT


# ---------------------------------------------------------------- registry

@require_safe
def recon_home(request):
    return redirect('recon_debts')


@require_safe
def recon_debts(request):
    ctx = _shell(request, 'debts')
    labels = ctx['r']
    on_date = _selected_date(request)
    rows = registry_rows(on_date)
    q = (request.GET.get('q') or '').strip()
    side = request.GET.get('side') or ''
    kind = request.GET.get('kind') or ''
    if q:
        rows = [r for r in rows if q.lower() in r['name'].lower() or q in (r['code'] or '')]
    if side in (SIDE_DEBIT, SIDE_CREDIT):
        rows = [r for r in rows if r['side'] == side]
    if kind in ('cp', 'tax'):
        rows = [r for r in rows if r['kind'] == kind]
    low = money(request.GET.get('from')) if request.GET.get('from') else None
    high = money(request.GET.get('to')) if request.GET.get('to') else None
    dpd_from = request.GET.get('dpd')
    if low is not None:
        rows = [r for r in rows if r['balance'] >= low]
    if high is not None:
        rows = [r for r in rows if r['balance'] <= high]
    if dpd_from not in (None, ''):
        try:
            floor = int(dpd_from)
        except ValueError:
            floor = 0
        rows = [r for r in rows if r['dpd'] >= floor]
    if request.GET.get('export') == '1':
        return _xlsx('qarzdorliklar.xlsx', workbook_bytes('Qarzdorliklar', [
            'T/R', 'Turi', 'Nomi', 'STIR / Soliq kodi', 'Debitor / Kreditor', 'Soni', 'Qoldiq',
        ], [
            [i, labels['kind_cp'] if r['kind'] == 'cp' else labels['kind_tax'], r['name'], r['code'],
             labels[r['side']], r['count'], r['balance']]
            for i, r in enumerate(rows, start=1)
        ]))
    ctx.update({
        'rows': rows, 'on_date': on_date, 'q': q, 'side': side, 'kind': kind,
        'filters_open': request.GET.get('filters') == '1' or bool(kind or request.GET.get('from') or request.GET.get('to') or request.GET.get('dpd')),
        'get': request.GET,
        'imported': request.session.pop('recon_import', None),
        'opening_open': request.GET.get('opening') == '1',
        'bank_open': request.GET.get('bank') == '1',
        'total_debit': sum((r['balance'] for r in rows if r['side'] == SIDE_DEBIT), ZERO),
        'total_credit': sum((r['balance'] for r in rows if r['side'] == SIDE_CREDIT), ZERO),
        'status_line': _status_line(labels),
        'accounts': BANK_ACCOUNTS,
        'tax_types': TaxType.objects.all(),
        'doc_kinds': DOC_KINDS,
        'cp_kinds': KINDS,
        'opening_default': date(on_date.year, 1, 1),
        'today': timezone.localdate(),
    })
    return render(request, 'payments/debts.html', ctx)


# ---------------------------------------------------------------- counterparty detail

def _cp_detail_data(cp, side, on_date, q=''):
    paid, advances, _tax = allocate(on_date)
    rows = [r for r in invoice_rows(on_date, paid) if r['obj'].counterparty_id == cp.pk and r['obj'].side == side]
    contracts = {}
    for row in rows:
        inv = row['obj']
        key = inv.contract_id or 0
        item = contracts.setdefault(key, {
            'contract': inv.contract, 'number': inv.contract.number if inv.contract else '—',
            'date': inv.contract.date if inv.contract else None,
            'amount': inv.contract.amount_uzs if inv.contract else ZERO,
            'invoices': [], 'invoice_sum': ZERO, 'paid': ZERO, 'balance': ZERO, 'dpd': 0,
        })
        item['invoices'].append(row)
        item['invoice_sum'] += row['amount']
        item['paid'] += row['paid']
        item['balance'] += row['balance']
        item['dpd'] = max(item['dpd'], row['dpd'])
    items = [c for c in contracts.values() if c['balance'] > 0]
    items.sort(key=lambda c: (c['date'] or date.min, c['number']))
    if q:
        items = [c for c in items if q.lower() in c['number'].lower()]
    totals = {
        'contracts': sum((c['amount'] for c in items), ZERO),
        'invoices': sum((c['invoice_sum'] for c in items), ZERO),
        'paid': sum((c['paid'] for c in items), ZERO),
        'balance': sum((c['balance'] for c in items), ZERO),
    }
    return items, totals, advances.get((cp.pk, side), ZERO)


@require_safe
def recon_cp_detail(request, pk):
    ctx = _shell(request, 'debts')
    labels = ctx['r']
    cp = get_object_or_404(Counterparty, pk=pk)
    profile = profile_for(cp)
    side = _side(request)
    on_date = _selected_date(request)
    q = (request.GET.get('q') or '').strip()
    items, totals, advance = _cp_detail_data(cp, side, on_date, q)
    if request.GET.get('export') == '1':
        data = []
        for c in items:
            data.append([c['number'], c['date'], c['amount'], c['invoice_sum'], c['paid'], c['balance'], ''])
            for r in c['invoices']:
                data.append(['', r['obj'].number, r['amount'], r['due'], r['paid'], r['balance'], r['dpd']])
        return _xlsx('kontragent.xlsx', workbook_bytes('Kontragent', [
            'Shartnoma / EHF', 'Sana / Muddat', 'Summa', 'Faktura / Muddat', 'To‘langan', 'Qoldiq', 'DPD',
        ], data))
    phones = list(profile.phones.values_list('number', flat=True))
    ctx.update({
        'cp': cp, 'profile': profile, 'side': side, 'on_date': on_date, 'q': q,
        'contracts': items, 'totals': totals, 'advance': advance,
        'phones': ', '.join(phones) or cp.phone or '—',
        'status_line': _status_line(labels, detail=True),
    })
    return render(request, 'payments/cp_detail.html', ctx)


# ---------------------------------------------------------------- tax detail

@require_safe
def recon_tax_detail(request, pk):
    ctx = _shell(request, 'debts')
    tax = get_object_or_404(TaxType, pk=pk)
    side = _side(request)
    on_date = _selected_date(request)
    q = (request.GET.get('q') or '').strip()
    docs = tax_document_rows(tax, on_date)
    docs = [d for d in docs if (d['diff'] > 0 if side == SIDE_CREDIT else d['diff'] < 0)]
    if q:
        docs = [d for d in docs if q.lower() in d['obj'].number.lower()]
    for d in docs:
        d['shown'] = abs(d['diff'])
    totals = {
        'assessed': sum((d['assessed'] for d in docs), ZERO),
        'paid': sum((d['paid'] for d in docs), ZERO),
        'balance': sum((d['shown'] for d in docs), ZERO),
    }
    if request.GET.get('export') == '1':
        return _xlsx('soliq.xlsx', workbook_bytes('Soliq', [
            'Hujjat sanasi', 'Hujjat raqami', 'Hujjat turi', 'Hisoblangan', 'To‘langan', 'Qoldiq',
        ], [[d['obj'].date, d['obj'].number, d['obj'].kind, d['assessed'], d['paid'], d['shown']] for d in docs]))
    ctx.update({'tax': tax, 'side': side, 'on_date': on_date, 'q': q, 'docs': docs, 'totals': totals})
    return render(request, 'payments/tax_detail.html', ctx)


@require_http_methods(['GET', 'POST'])
def recon_tax_doc(request, pk):
    ctx = _shell(request, 'debts')
    doc = get_object_or_404(TaxDocument.objects.select_related('tax_type'), pk=pk)
    if request.method == 'POST':
        blocked = _guard(request)
        if blocked:
            return blocked
        doc.number = (request.POST.get('number') or doc.number).strip()
        doc.date = _parse_date(request.POST.get('date'), doc.date)
        doc.kind = request.POST.get('kind') or doc.kind
        doc.assessed = money(request.POST.get('assessed'))
        doc.paid_before = money(request.POST.get('paid'))
        doc.save()
        messages.success(request, ctx['r']['saved'])
        return redirect('recon_tax_doc', pk=doc.pk)
    rows = [r for r in tax_document_rows(doc.tax_type, timezone.localdate()) if r['obj'].pk == doc.pk]
    ctx.update({'doc': doc, 'row': rows[0] if rows else None, 'doc_kinds': DOC_KINDS})
    return render(request, 'payments/tax_doc.html', ctx)


# ---------------------------------------------------------------- PDF

@require_safe
def recon_act_pdf(request, kind, pk):
    _shell(request, 'debts')
    side = _side(request)
    on_date = _selected_date(request)
    org = ORG_DATA
    if kind == 'cp':
        cp = get_object_or_404(Counterparty, pk=pk)
        profile = profile_for(cp)
        items, totals, _adv = _cp_detail_data(cp, side, on_date)
        ops = []
        for c in items:
            for r in c['invoices']:
                ops.append((r['obj'].date, f"EHF {r['obj'].number}", r['amount'], ZERO))
                if r['paid']:
                    ops.append((r['obj'].date, f"To‘lov ({r['obj'].number})", ZERO, r['paid']))
        ops.sort(key=lambda o: o[0])
        party = [f"Kontragent: {cp.name}, STIR {cp.stir}", f"Rahbar: {profile.director or '—'}"]
        balance = totals['balance']
        code = cp.stir
    else:
        tax = get_object_or_404(TaxType, pk=pk)
        docs = [d for d in tax_document_rows(tax, on_date) if (d['diff'] > 0) == (side == SIDE_CREDIT) and d['diff'] != 0]
        ops = []
        for d in docs:
            ops.append((d['obj'].date, f"{d['obj'].number} {d['obj'].kind}", d['assessed'], d['paid']))
        party = [f"Soliq: {tax.name}, kodi {tax.code}"]
        balance = sum((abs(d['diff']) for d in docs), ZERO)
        code = tax.code
    debit_total = sum((o[2] for o in ops), ZERO)
    credit_total = sum((o[3] for o in ops), ZERO)
    if side == SIDE_DEBIT and kind == 'cp':
        sentence = f"{on_date.strftime('%d.%m.%Y')} holatiga kontragent qarzi: {som(balance)} so‘m (Debitor)."
    elif kind == 'cp':
        sentence = f"{on_date.strftime('%d.%m.%Y')} holatiga korxona qarzi: {som(balance)} so‘m (Kreditor)."
    elif side == SIDE_CREDIT:
        sentence = f"{on_date.strftime('%d.%m.%Y')} holatiga soliq qarzdorligi: {som(balance)} so‘m."
    else:
        sentence = f"{on_date.strftime('%d.%m.%Y')} holatiga ortiqcha soliq to‘lovi: {som(balance)} so‘m."
    pdf = akt_sverka_pdf({
        'date': on_date,
        'parties': [f"Korxona: {org['name']}, STIR {org['stir']}", f"Rahbar: {org['director']}"] + party,
        'ops': ops, 'debit_total': debit_total, 'credit_total': credit_total, 'conclusion': [sentence],
    })
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="akt-sverka-{code}-{on_date:%Y%m%d}.pdf"'
    return response


# ---------------------------------------------------------------- opening balances

def _opening_template(subject):
    if subject == 'tax':
        return _xlsx('qoldiq-soliq-shablon.xlsx', workbook_bytes('Soliq', TAX_HEADERS, []))
    return _xlsx('qoldiq-kontragent-shablon.xlsx', workbook_bytes('Kontragent', PARTY_HEADERS, []))


@require_safe
def recon_opening_template(request):
    _shell(request, 'debts')
    return _opening_template(request.GET.get('subject') or 'tax')


def _side_from_text(value):
    value = (value or '').strip().lower()
    return SIDE_CREDIT if value.startswith(('kred', 'payable', 'кред')) else SIDE_DEBIT


@require_POST
def recon_opening_import(request):
    """Parse an Excel file and hand the rows back to the modal through the session."""
    ctx = _shell(request, 'debts')
    blocked = _guard(request)
    if blocked:
        return blocked
    subject = request.POST.get('subject') or 'tax'
    uploaded = request.FILES.get('file')
    rows, errors = [], []
    if uploaded:
        try:
            _headers, raw_rows = read_rows(uploaded)
        except Exception:
            raw_rows = []
            errors.append('fayl o‘qilmadi')
        for idx, raw in enumerate(raw_rows, start=2):
            if subject == 'tax':
                row = {
                    'side': _side_from_text(text(raw.get('Qarzdorlik turi'))),
                    'date': parse_date(raw.get('Hujjat sanasi')),
                    'number': text(raw.get('Hujjat raqami')),
                    'kind': text(raw.get('Hujjat turi')) or TaxDocument.KIND_REPORT,
                    'tax': text(raw.get('Soliq nomi')),
                    'code': text(raw.get('Soliq kodi')),
                    'amount': text(raw.get('Qoldiq')),
                }
                if not (row['date'] and row['number'] and row['amount']):
                    errors.append(f'{idx}-qator')
                    continue
            else:
                row = {key: text(raw.get(head)) for key, head in zip(
                    ['odate', 'side', 'name', 'stir', 'director', 'phone', 'kind', 'account', 'mfo', 'contract',
                     'start', 'end', 'amount', 'ehf', 'ehf_date', 'ehf_amount', 'paid', 'balance'], PARTY_HEADERS)}
                row['side'] = _side_from_text(row['side'])
                for key in ('start', 'end', 'ehf_date'):
                    parsed = parse_date(raw.get(dict(zip(
                        ['start', 'end', 'ehf_date'], ['Boshlanish sanasi', 'Tugash sanasi', 'EHF sanasi']))[key]))
                    row[key] = parsed.isoformat() if parsed else ''
                if not (row['name'] and row['stir'] and row['director'] and row['contract']):
                    errors.append(f'{idx}-qator')
                    continue
            if isinstance(row.get('date'), date):
                row['date'] = row['date'].isoformat()
            rows.append(row)
    if errors:
        messages.error(request, ctx['r']['import_errors'].format(errors=', '.join(errors)))
    request.session['recon_import'] = {'subject': subject, 'rows': rows}
    messages.success(request, ctx['r']['imported'].format(n=len(rows)))
    return redirect(reverse('recon_debts') + '?opening=1')


def _tax_by_name_or_code(name, code):
    tax = None
    if code:
        tax = TaxType.objects.filter(code=code).first()
    if tax is None and name:
        tax = TaxType.objects.filter(name__iexact=name).first()
    if tax is None and name:
        code = code or str(TaxType.objects.count() + 1)
        tax = TaxType.objects.create(name=name, code=code)
    return tax


@require_POST
def recon_opening_save(request):
    ctx = _shell(request, 'debts')
    blocked = _guard(request)
    if blocked:
        return blocked
    labels = ctx['r']
    subject = request.POST.get('subject') or 'tax'
    side = request.POST.get('side') if request.POST.get('side') in (SIDE_DEBIT, SIDE_CREDIT) else SIDE_DEBIT
    opening_date = _parse_date(request.POST.get('opening_date'), date(timezone.localdate().year, 1, 1))
    saved = 0
    with transaction.atomic():
        if subject == 'tax':
            dates = request.POST.getlist('doc_date')
            for i, raw_date in enumerate(dates):
                def col(name):
                    values = request.POST.getlist(name)
                    return values[i] if i < len(values) else ''
                when = _parse_date(raw_date)
                number = col('doc_number').strip()
                amount = money(col('amount'))
                row_side = col('row_side') or side
                tax = _tax_by_name_or_code(col('tax_name').strip(), col('tax_code').strip())
                if not (when and number and amount > 0 and tax):
                    continue
                TaxDocument.objects.update_or_create(tax_type=tax, number=number, defaults={
                    'date': when, 'kind': col('doc_kind') or TaxDocument.KIND_REPORT,
                    'assessed': amount if row_side == SIDE_CREDIT else ZERO,
                    'paid_before': amount if row_side == SIDE_DEBIT else ZERO,
                    'opening': True, 'opening_side': row_side,
                })
                saved += 1
        else:
            name = (request.POST.get('name') or '').strip()
            stir = (request.POST.get('stir') or '').strip()
            director = (request.POST.get('director') or '').strip()
            if not (name and stir and director):
                messages.error(request, labels['required_missing'])
                return redirect(reverse('recon_debts') + '?opening=1')
            cp, _ = Counterparty.objects.get_or_create(stir=stir, defaults={'name': name})
            cp.name = name
            cp.phone = (request.POST.get('phone') or cp.phone).strip()
            cp.account = (request.POST.get('account') or cp.account).strip()
            cp.mfo = (request.POST.get('mfo') or cp.mfo).strip()
            cp.save()
            profile = profile_for(cp)
            profile.director = director
            profile.kind = request.POST.get('kind') or profile.kind
            profile.save()
            if cp.phone and not profile.phones.exists():
                CounterpartyPhone.objects.create(profile=profile, number=cp.phone, is_primary=True)
            numbers = request.POST.getlist('contract_number')
            for i, number in enumerate(numbers):
                def col(field):
                    values = request.POST.getlist(field)
                    return values[i] if i < len(values) else ''
                number = number.strip()
                if not number:
                    continue
                row_side = col('row_side') or side
                contract, _ = Contract.objects.update_or_create(counterparty=cp, number=number, defaults={
                    'date': _parse_date(col('start')), 'end_date': _parse_date(col('end')),
                    'amount': money(col('contract_amount')),
                })
                ehf = col('ehf_number').strip()
                if ehf:
                    Invoice.objects.update_or_create(counterparty=cp, number=ehf, side=row_side, defaults={
                        'contract': contract, 'date': _parse_date(col('ehf_date'), opening_date),
                        'amount': money(col('ehf_amount')), 'paid_before': money(col('paid')), 'opening': True,
                    })
                elif money(col('balance')) > 0:
                    Invoice.objects.update_or_create(counterparty=cp, number=f'{number}-qoldiq', side=row_side, defaults={
                        'contract': contract, 'date': opening_date, 'amount': money(col('balance')),
                        'paid_before': ZERO, 'opening': True, 'due_date': opening_date,
                    })
                saved += 1
        OpeningBatch.objects.create(date=opening_date, subject=subject)
    if not saved:
        messages.error(request, labels['required_missing'])
        return redirect(reverse('recon_debts') + '?opening=1')
    messages.success(request, labels['confirmed'])
    return redirect('recon_debts')


# ---------------------------------------------------------------- bank statement

@require_safe
def recon_bank_template(request):
    _shell(request, 'debts')
    return _xlsx('bank-oborotka-shablon.xlsx', workbook_bytes('Oborotka', BANK_HEADERS, []))


@require_POST
def recon_bank_upload(request):
    ctx = _shell(request, 'debts')
    blocked = _guard(request)
    if blocked:
        return blocked
    uploaded = request.FILES.get('file')
    period_to = _parse_date(request.POST.get('period_to'))
    if not uploaded or not period_to:
        messages.error(request, ctx['r']['required_missing'])
        return redirect('recon_debts')
    try:
        _headers, rows = read_rows(uploaded)
    except Exception:
        messages.error(request, ctx['r']['import_errors'].format(errors='fayl'))
        return redirect('recon_debts')
    statement = BankStatement.objects.create(
        account=request.POST.get('account') or '', period_from=_parse_date(request.POST.get('period_from')),
        period_to=period_to, file_name=uploaded.name[:255],
    )
    created = skipped = 0
    for raw in rows:
        when = parse_date(raw.get('Sana'))
        incoming = money(raw.get('Kirim'))
        outgoing = money(raw.get('Chiqim'))
        if not when or (incoming <= 0 and outgoing <= 0):
            skipped += 1
            continue
        doc_number = text(raw.get('Hujjat raqami'))
        if BankLine.objects.filter(date=when, doc_number=doc_number, incoming=incoming, outgoing=outgoing,
                                   statement__account=statement.account).exclude(statement=statement).exists():
            skipped += 1
            continue
        BankLine.objects.create(
            statement=statement, date=when, doc_number=doc_number, counterparty_name=text(raw.get('Kontragent nomi')),
            stir=text(raw.get('STIR')), contract_number=text(raw.get('Shartnoma raqami')),
            invoice_number=text(raw.get('EHF raqami')), incoming=incoming, outgoing=outgoing,
            purpose=text(raw.get('To‘lov maqsadi'))[:500], tax_code=text(raw.get('Soliq kodi')),
        )
        created += 1
    if not created:
        statement.delete()
    messages.success(request, ctx['r']['bank_saved'].format(n=created, skipped=skipped))
    return redirect('recon_debts')


# ---------------------------------------------------------------- counterparties

def _party_rows(today):
    summary = counterparty_summaries(today)
    rows = []
    for profile in ReconProfile.objects.select_related('counterparty'):
        cp = profile.counterparty
        info = summary.get(cp.pk, {'active': 0, 'inactive': 0, 'dpd': 0, 'klass': 'A', 'is_active': True})
        phones = list(profile.phones.values_list('number', flat=True))
        rows.append({
            'profile': profile, 'cp': cp, 'info': info,
            'phone': phones[0] if phones else (cp.phone or ''),
            'phones': phones,
        })
    return rows


@require_safe
def recon_parties(request):
    ctx = _shell(request, 'parties')
    today = timezone.localdate()
    show = request.GET.get('show') if request.GET.get('show') in ('active', 'inactive') else 'active'
    q = (request.GET.get('q') or '').strip()
    rows = _party_rows(today)
    rows = [r for r in rows if r['info']['is_active'] == (show == 'active')]
    if q:
        rows = [r for r in rows if q.lower() in r['cp'].name.lower() or q in (r['cp'].stir or '')]
    if request.GET.get('export') == '1':
        return _xlsx('kontragentlar.xlsx', workbook_bytes('Kontragentlar', [
            'Kontragent', 'STIR / TIN', 'Rahbar', 'Telefon', 'Aktiv', 'Noaktiv', 'DPD', 'Klass',
        ], [[r['cp'].name, r['profile'].id_label, r['profile'].director, r['phone'], r['info']['active'],
             r['info']['inactive'], r['info']['dpd'], r['info']['klass']] for r in rows]))
    ctx.update({
        'rows': rows, 'show': show, 'q': q, 'kinds': KINDS, 'countries': COUNTRIES,
        'contract_kinds': CONTRACT_KINDS, 'currencies': CURRENCIES,
    })
    return render(request, 'payments/parties.html', ctx)


def _save_phones(profile, numbers, primary_index=0):
    numbers = [n.strip() for n in numbers if n and n.strip()]
    profile.phones.all().delete()
    for idx, number in enumerate(numbers):
        CounterpartyPhone.objects.create(profile=profile, number=number, is_primary=(idx == primary_index))
    cp = profile.counterparty
    cp.phone = numbers[primary_index] if numbers and primary_index < len(numbers) else (numbers[0] if numbers else '')
    cp.save(update_fields=['phone'])


def _apply_profile(profile, post):
    cp = profile.counterparty
    profile.residency = post.get('residency') if post.get('residency') in ('resident', 'nonresident') else 'resident'
    profile.country = (post.get('country') or profile.country).strip()
    profile.foreign_id = (post.get('foreign_id') or '').strip()
    profile.director = (post.get('director') or '').strip()
    profile.kind = post.get('kind') or profile.kind
    profile.swift = (post.get('swift') or '').strip()
    profile.save()
    cp.name = (post.get('name') or cp.name).strip()
    cp.mfo = (post.get('mfo') or '').strip()
    cp.account = (post.get('account') or '').strip()
    cp.save()


@require_POST
def recon_party_add(request):
    ctx = _shell(request, 'parties')
    blocked = _guard(request, 'recon_parties')
    if blocked:
        return blocked
    labels = ctx['r']
    name = (request.POST.get('name') or '').strip()
    stir = (request.POST.get('stir') or '').strip()
    director = (request.POST.get('director') or '').strip()
    residency = request.POST.get('residency') or 'resident'
    if not name or not director or (residency == 'resident' and not stir):
        messages.error(request, labels['required_missing'])
        return redirect('recon_parties')
    key = stir or f"NR-{(request.POST.get('foreign_id') or name)[:10]}"
    cp, _ = Counterparty.objects.get_or_create(stir=key, defaults={'name': name})
    profile = profile_for(cp)
    _apply_profile(profile, request.POST)
    _save_phones(profile, request.POST.getlist('phone'))
    numbers = request.POST.getlist('c_number')
    for i, number in enumerate(numbers):
        def col(field):
            values = request.POST.getlist(field)
            return values[i] if i < len(values) else ''
        number = number.strip()
        if not number:
            continue
        currency = col('c_currency') or 'UZS'
        contract, _ = Contract.objects.update_or_create(counterparty=cp, number=number, defaults={
            'date': _parse_date(col('c_date')), 'end_date': _parse_date(col('c_end')),
            'kind': col('c_kind') or CONTRACT_KINDS[0], 'amount': money(col('c_amount')), 'currency': currency,
            'rate': money(col('c_rate')) or (Decimal('1') if currency == 'UZS' else ZERO),
        })
        upload = request.FILES.get(f'c_file_{i}')
        if upload:
            contract.file = upload
            contract.save(update_fields=['file'])
    messages.success(request, labels['saved'])
    return redirect('recon_parties')


@require_POST
def recon_party_edit(request, pk):
    ctx = _shell(request, 'parties')
    blocked = _guard(request, 'recon_parties')
    if blocked:
        return blocked
    profile = get_object_or_404(ReconProfile, pk=pk)
    if not (request.POST.get('name') or '').strip() or not (request.POST.get('director') or '').strip():
        messages.error(request, ctx['r']['required_missing'])
        return redirect('recon_parties')
    new_stir = (request.POST.get('stir') or '').strip()
    if new_stir and new_stir != profile.counterparty.stir and not Counterparty.objects.filter(stir=new_stir).exists():
        profile.counterparty.stir = new_stir
    _apply_profile(profile, request.POST)
    try:
        primary = int(request.POST.get('primary') or 0)
    except ValueError:
        primary = 0
    _save_phones(profile, request.POST.getlist('phone'), primary)
    messages.success(request, ctx['r']['saved'])
    return redirect(request.POST.get('next') or 'recon_parties')


@require_safe
def recon_party_template(request):
    _shell(request, 'parties')
    return _xlsx('kontragentlar-shablon.xlsx', workbook_bytes('Kontragentlar', DIRECTORY_HEADERS, []))


@require_POST
def recon_party_import(request):
    ctx = _shell(request, 'parties')
    blocked = _guard(request, 'recon_parties')
    if blocked:
        return blocked
    uploaded = request.FILES.get('file')
    count = 0
    if uploaded:
        try:
            _h, rows = read_rows(uploaded)
        except Exception:
            rows = []
        for raw in rows:
            name, stir = text(raw.get('Korxona nomi')), text(raw.get('STIR'))
            director = text(raw.get('Rahbar F.I.Sh.'))
            if not (name and stir and director):
                continue
            cp, _ = Counterparty.objects.get_or_create(stir=stir, defaults={'name': name})
            profile = profile_for(cp)
            _apply_profile(profile, {
                'name': name, 'director': director, 'residency': 'nonresident' if text(raw.get('Rezidentlik')).lower().startswith('no') else 'resident',
                'country': text(raw.get('Davlat')), 'foreign_id': text(raw.get('TIN')), 'kind': text(raw.get('Kontragent turi')),
                'mfo': text(raw.get('MFO')), 'account': text(raw.get('Bank hisob raqami')),
            })
            if text(raw.get('Telefon')):
                _save_phones(profile, [text(raw.get('Telefon'))])
            number = text(raw.get('Shartnoma raqami'))
            if number:
                Contract.objects.update_or_create(counterparty=cp, number=number, defaults={
                    'date': parse_date(raw.get('Shartnoma sanasi')), 'end_date': parse_date(raw.get('Tugash sanasi')),
                    'kind': text(raw.get('Shartnoma turi')) or CONTRACT_KINDS[0], 'amount': money(raw.get('Summasi')),
                    'currency': text(raw.get('Valyuta')) or 'UZS',
                })
            count += 1
    messages.success(request, ctx['r']['imported'].format(n=count))
    return redirect('recon_parties')


# ---------------------------------------------------------------- contracts

def _contract_rows(today, on_date, cp=None):
    paid = allocate(on_date)[0]
    rows_by_contract = {}
    loose = []
    for row in invoice_rows(on_date, paid):
        if row['obj'].contract_id:
            rows_by_contract.setdefault(row['obj'].contract_id, []).append(row)
        else:
            loose.append(row)
    qs = Contract.objects.select_related('counterparty')
    if cp:
        qs = qs.filter(counterparty=cp)
    out = []
    for contract in qs:
        invoices = rows_by_contract.get(contract.pk, [])
        balance = sum((r['balance'] for r in invoices), ZERO)
        dpd = max([r['dpd'] for r in invoices] or [0])
        out.append({
            'obj': contract, 'active': contract.is_active(today), 'invoices': invoices,
            'invoice_sum': sum((r['amount'] for r in invoices), ZERO),
            'paid': sum((r['paid'] for r in invoices), ZERO),
            'balance': balance, 'dpd': dpd, 'klass': discipline(dpd),
            'fx_missing': contract.currency != 'UZS' and not contract.rate,
        })
    return out


@require_http_methods(['GET', 'POST'])
def recon_contracts(request, pk=None):
    ctx = _shell(request, 'parties')
    labels = ctx['r']
    today = timezone.localdate()
    cp = get_object_or_404(Counterparty, pk=pk) if pk else None
    profile = profile_for(cp) if cp else None
    if request.method == 'POST':
        blocked = _guard(request, 'recon_parties')
        if blocked:
            return blocked
        with transaction.atomic():
            for contract in Contract.objects.filter(pk__in=request.POST.getlist('contract_id')):
                prefix = f'c{contract.pk}_'
                contract.number = (request.POST.get(prefix + 'number') or contract.number).strip()
                contract.date = _parse_date(request.POST.get(prefix + 'date'), contract.date)
                contract.end_date = _parse_date(request.POST.get(prefix + 'end'), contract.end_date)
                contract.amount = money(request.POST.get(prefix + 'amount'))
                contract.currency = request.POST.get(prefix + 'currency') or contract.currency
                if request.POST.get(prefix + 'status') in ('active', 'inactive'):
                    contract.closed = request.POST.get(prefix + 'status') == 'inactive' and (
                        contract.end_date is None or contract.end_date >= today)
                    if request.POST.get(prefix + 'status') == 'active':
                        contract.closed = False
                        if contract.end_date and contract.end_date < today:
                            contract.end_date = None
                contract.save()
            for inv in Invoice.objects.filter(pk__in=request.POST.getlist('invoice_id')):
                prefix = f'i{inv.pk}_'
                inv.number = (request.POST.get(prefix + 'number') or inv.number).strip()
                inv.date = _parse_date(request.POST.get(prefix + 'date'), inv.date)
                inv.amount = money(request.POST.get(prefix + 'amount'))
                inv.due_date = _parse_date(request.POST.get(prefix + 'due'), inv.due_date)
                inv.paid_before = money(request.POST.get(prefix + 'paid'))
                inv.save()
            new_number = (request.POST.get('new_invoice_number') or '').strip()
            new_contract = request.POST.get('new_invoice_contract')
            if new_number and new_contract:
                contract = Contract.objects.filter(pk=new_contract).first()
                if contract:
                    Invoice.objects.create(
                        counterparty=contract.counterparty, contract=contract, side=request.POST.get('new_invoice_side') or SIDE_DEBIT,
                        number=new_number, date=_parse_date(request.POST.get('new_invoice_date'), today),
                        due_date=_parse_date(request.POST.get('new_invoice_due')),
                        amount=money(request.POST.get('new_invoice_amount')),
                    )
        messages.success(request, labels['saved'])
        return redirect(request.path)
    rows = _contract_rows(today, today, cp)
    q = (request.GET.get('q') or '').strip()
    status = request.GET.get('status') or ''
    date_from = _parse_date(request.GET.get('from'))
    date_to = _parse_date(request.GET.get('to'))
    kind = request.GET.get('kind') or ''
    currency = request.GET.get('currency') or ''
    klass = request.GET.get('klass') or ''
    if q:
        rows = [r for r in rows if q.lower() in r['obj'].counterparty.name.lower() or q in r['obj'].counterparty.stir or q.lower() in r['obj'].number.lower()]
    if status in ('active', 'inactive'):
        rows = [r for r in rows if r['active'] == (status == 'active')]
    if date_from:
        rows = [r for r in rows if r['obj'].date and r['obj'].date >= date_from]
    if date_to:
        rows = [r for r in rows if r['obj'].date and r['obj'].date <= date_to]
    if kind:
        rows = [r for r in rows if r['obj'].kind == kind]
    if currency:
        rows = [r for r in rows if r['obj'].currency == currency]
    if klass:
        rows = [r for r in rows if r['klass'] == klass]
    if request.GET.get('export') == '1':
        return _xlsx('shartnomalar.xlsx', workbook_bytes('Shartnomalar', [
            'Kontragent', 'STIR', 'Shartnoma', 'Sana', 'Tugash', 'Holati', 'Summa', 'Valyuta', 'Qoldiq', 'EHF', 'To‘lov', 'DPD', 'Klass',
        ], [[r['obj'].counterparty.name, r['obj'].counterparty.stir, r['obj'].number, r['obj'].date, r['obj'].end_date,
             'Aktiv' if r['active'] else 'Noaktiv', r['obj'].amount, r['obj'].currency, r['balance'], r['invoice_sum'],
             r['paid'], r['dpd'], r['klass']] for r in rows]))
    party_active = True
    if profile:
        info = counterparty_summaries(today).get(cp.pk, {'is_active': True})
        party_active = info['is_active']
    groups = []
    if party_active:
        groups.append(('active_contracts', [r for r in rows if r['active']]))
        groups.append(('inactive_contracts', [r for r in rows if not r['active']]))
    else:
        groups.append(('inactive_contracts', [r for r in rows if not r['active']]))
    ctx.update({
        'cp': cp, 'profile': profile, 'groups': groups, 'q': q, 'status': status, 'get': request.GET,
        'filters_open': request.GET.get('filters') == '1' or bool(kind or currency or klass),
        'contract_kinds': CONTRACT_KINDS, 'currencies': CURRENCIES, 'parties': Counterparty.objects.all(),
        'today': today, 'party_active': party_active,
    })
    return render(request, 'payments/contracts.html', ctx)


@require_POST
def recon_contract_add(request):
    ctx = _shell(request, 'parties')
    blocked = _guard(request, 'recon_parties')
    if blocked:
        return blocked
    cp = Counterparty.objects.filter(pk=request.POST.get('counterparty')).first()
    number = (request.POST.get('number') or '').strip()
    if not cp or not number:
        messages.error(request, ctx['r']['required_missing'])
        return redirect('recon_contracts')
    currency = request.POST.get('currency') or 'UZS'
    Contract.objects.update_or_create(counterparty=cp, number=number, defaults={
        'date': _parse_date(request.POST.get('date')), 'end_date': _parse_date(request.POST.get('end')),
        'kind': request.POST.get('kind') or CONTRACT_KINDS[0], 'amount': money(request.POST.get('amount')),
        'currency': currency, 'rate': money(request.POST.get('rate')) or (Decimal('1') if currency == 'UZS' else ZERO),
    })
    messages.success(request, ctx['r']['saved'])
    target = request.POST.get('next') or reverse('recon_contracts')
    return redirect(target)


def recon_old(request):
    return redirect('recon_debts')
