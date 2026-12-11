"""Kardex posting, weighted-average cost, period locks, document numbers."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from .models import (
    DocStatus,
    Issue,
    KardexLine,
    OpeningBalance,
    PeriodLock,
    Receipt,
    ReceiptExtraCost,
    ReceiptLine,
    StockBalance,
    Stocktake,
    WarehouseTransfer,
)

ZERO = Decimal('0')
Q3 = Decimal('0.001')
Q2 = Decimal('0.01')


def money(value) -> Decimal:
    return Decimal(value or 0).quantize(Q2, rounding=ROUND_HALF_UP)


def qty(value) -> Decimal:
    return Decimal(value or 0).quantize(Q3, rounding=ROUND_HALF_UP)


def period_locked(when: datetime | None = None) -> bool:
    when = when or timezone.now()
    return PeriodLock.objects.filter(year=when.year, month=when.month, locked=True).exists()


def next_number(prefix: str, year: int | None = None) -> str:
    year = year or timezone.now().year
    # Simple sequence from existing numbers with same prefix/year.
    from django.apps import apps
    models = [Receipt, Issue, WarehouseTransfer, Stocktake, OpeningBalance]
    count = 0
    for model in models:
        count += model.objects.filter(number__startswith=f'{prefix}-', number__endswith=f'/{year}').count()
    return f'{prefix}-{count + 1:03d}/{year}'


def _balance(product_id: int, warehouse_id: int) -> StockBalance:
    bal, _ = StockBalance.objects.select_for_update().get_or_create(
        product_id=product_id, warehouse_id=warehouse_id,
    )
    return bal


def _apply_in(product_id, warehouse_id, when, qty_in, unit_cost, doc_type, doc_id, doc_number, label, party='', activity_id=None):
    bal = _balance(product_id, warehouse_id)
    qty_in = qty(qty_in)
    unit_cost = money(unit_cost)
    amount = money(qty_in * unit_cost)
    new_qty = qty(bal.qty + qty_in)
    new_cost = money(bal.total_cost + amount)
    new_unit = money(new_cost / new_qty) if new_qty else ZERO
    bal.qty = new_qty
    bal.total_cost = new_cost
    bal.unit_cost = new_unit
    bal.save(update_fields=['qty', 'total_cost', 'unit_cost', 'updated_at'])
    return KardexLine.objects.create(
        product_id=product_id, warehouse_id=warehouse_id, activity_id=activity_id,
        occurred_at=when, doc_type=doc_type, doc_id=doc_id, doc_number=doc_number,
        label=label, party=party, qty_in=qty_in, qty_out=ZERO, unit_cost=unit_cost,
        amount=amount, balance_qty=new_qty, balance_cost=new_cost,
    )


def _apply_out(product_id, warehouse_id, when, qty_out, doc_type, doc_id, doc_number, label, party='', activity_id=None, unit_cost=None):
    bal = _balance(product_id, warehouse_id)
    qty_out = qty(qty_out)
    if qty_out > bal.qty:
        raise ValueError(f'Yetarli qoldiq yo‘q: kerak {qty_out}, bor {bal.qty}')
    unit_cost = money(unit_cost if unit_cost is not None else bal.unit_cost)
    amount = money(qty_out * unit_cost)
    new_qty = qty(bal.qty - qty_out)
    new_cost = money(bal.total_cost - amount)
    if new_qty <= 0:
        new_qty, new_cost, new_unit = ZERO, ZERO, ZERO
    else:
        new_unit = money(new_cost / new_qty)
    bal.qty = new_qty
    bal.total_cost = new_cost
    bal.unit_cost = new_unit
    bal.save(update_fields=['qty', 'total_cost', 'unit_cost', 'updated_at'])
    return KardexLine.objects.create(
        product_id=product_id, warehouse_id=warehouse_id, activity_id=activity_id,
        occurred_at=when, doc_type=doc_type, doc_id=doc_id, doc_number=doc_number,
        label=label, party=party, qty_in=ZERO, qty_out=qty_out, unit_cost=unit_cost,
        amount=amount, balance_qty=new_qty, balance_cost=new_cost,
    )


def allocate_extra_costs(receipt: Receipt) -> None:
    extras = list(receipt.extra_costs.all())
    lines = list(receipt.lines.select_related('product'))
    if not extras or not lines:
        return
    for line in lines:
        line.unit_cost = money(line.price + (line.delivery / line.qty if line.qty else ZERO))
    for extra in extras:
        if extra.alloc_method == ReceiptExtraCost.ALLOC_QTY:
            base = sum((ln.qty for ln in lines), ZERO) or Decimal('1')
            for ln in lines:
                share = money(extra.amount * (ln.qty / base))
                ln.unit_cost = money(ln.unit_cost + (share / ln.qty if ln.qty else ZERO))
                ln.delivery = money(ln.delivery + share)
        else:
            base = sum((ln.price * ln.qty for ln in lines), ZERO) or Decimal('1')
            for ln in lines:
                share = money(extra.amount * ((ln.price * ln.qty) / base))
                ln.unit_cost = money(ln.unit_cost + (share / ln.qty if ln.qty else ZERO))
                ln.delivery = money(ln.delivery + share)
    ReceiptLine.objects.bulk_update(lines, ['unit_cost', 'delivery'])


@transaction.atomic
def confirm_receipt(receipt: Receipt) -> Receipt:
    if receipt.status == DocStatus.CONFIRMED:
        return receipt
    if period_locked(datetime.combine(receipt.receipt_date, datetime.min.time())):
        raise ValueError('Davr yopilgan')
    if not receipt.activity_id:
        # Multi-activity gate: leave pending unless single default activity auto-bound earlier.
        receipt.status = DocStatus.PENDING_ACTIVITY
        receipt.save(update_fields=['status', 'updated_at'])
        return receipt
    allocate_extra_costs(receipt)
    when = timezone.make_aware(datetime.combine(receipt.receipt_date, datetime.min.time().replace(hour=12)))
    party = receipt.counterparty_name or ''
    for line in receipt.lines.select_related('product'):
        wh_id = (line.warehouse_id or receipt.warehouse_id)
        if not wh_id:
            raise ValueError('Ombor tanlanmagan')
        unit = line.unit_cost or line.price
        _apply_in(
            line.product_id, wh_id, when, line.qty, unit,
            KardexLine.DOC_RECEIPT, receipt.pk, receipt.number or '', 'Kirim', party, receipt.activity_id,
        )
    receipt.status = DocStatus.CONFIRMED
    receipt.confirmed_at = timezone.now()
    receipt.save(update_fields=['status', 'confirmed_at', 'updated_at'])
    return receipt


@transaction.atomic
def confirm_issue(issue: Issue) -> Issue:
    if issue.status == DocStatus.CONFIRMED:
        return issue
    if period_locked(issue.issued_at):
        raise ValueError('Davr yopilgan')
    if issue.kind == Issue.KIND_SALE and issue.power_of_attorney:
        missing = not all([issue.poa_number, issue.poa_date, issue.poa_pinfl, issue.poa_name])
        if missing:
            raise ValueError('Ishonchnoma maydonlari to‘liq emas')
        if issue.poa_pinfl and len(issue.poa_pinfl) != 14:
            raise ValueError('JShShIR 14 raqam bo‘lishi kerak')
    party = issue.counterparty_name or ''
    label = {
        Issue.KIND_SALE: 'Chiqim',
        Issue.KIND_WRITEOFF: 'Hisobdan chiqarish',
        Issue.KIND_PRODUCTION: 'Ishlab chiqarishga',
        Issue.KIND_RETURN: 'Vozvrat',
        Issue.KIND_SHORTAGE: 'Kamomad',
    }.get(issue.kind, 'Chiqim')
    for line in issue.lines.select_related('product'):
        _apply_out(
            line.product_id, issue.warehouse_id, issue.issued_at, line.qty,
            KardexLine.DOC_ISSUE, issue.pk, issue.number or '', label, party, issue.activity_id,
            unit_cost=line.unit_cost or None,
        )
    if issue.kind in (Issue.KIND_SALE, Issue.KIND_RETURN):
        _push_ehf_draft(issue)
    issue.status = DocStatus.CONFIRMED
    issue.confirmed_at = timezone.now()
    issue.save(update_fields=['status', 'confirmed_at', 'updated_at', 'ehf_document'])
    return issue


def _push_ehf_draft(issue: Issue) -> None:
    """Create a minimal EHF draft document linked to the issue."""
    try:
        from ehf.models import Document, DocumentLine
    except Exception:  # noqa: BLE001
        return
    if issue.ehf_document_id:
        return
    kind = Document.KIND_INVOICE if issue.kind == Issue.KIND_SALE else Document.KIND_INVOICE
    doc = Document.objects.create(
        direction=Document.DIR_OUT,
        kind=kind,
        status=Document.ST_DRAFT,
        is_draft=True,
        number=issue.number or '',
        doc_date=issue.issued_at.date(),
        counterparty_name=issue.counterparty_name,
        stir=issue.stir,
        contract_number=issue.contract_number,
        amount_wo_vat=issue.total_sale - issue.total_vat,
        vat_amount=issue.total_vat,
        amount_with_vat=issue.total_sale or issue.total_cost,
        note=f'TMZ {issue.kind} #{issue.pk}',
    )
    for i, line in enumerate(issue.lines.select_related('product'), start=1):
        DocumentLine.objects.create(
            document=doc,
            position=i,
            name=line.product.name,
            unit=line.product.unit,
            qty=line.qty,
            price=line.sale_price or line.unit_cost,
            vat_rate=line.vat_rate,
        )
    doc.recalculate()
    doc.save()
    issue.ehf_document = doc


@transaction.atomic
def confirm_transfer(transfer: WarehouseTransfer) -> WarehouseTransfer:
    if transfer.status == DocStatus.CONFIRMED:
        return transfer
    if period_locked(transfer.transferred_at):
        raise ValueError('Davr yopilgan')
    if transfer.source_id == transfer.destination_id:
        raise ValueError('Bir xil ombor')
    for line in transfer.lines.select_related('product'):
        _apply_out(
            line.product_id, transfer.source_id, transfer.transferred_at, line.qty,
            KardexLine.DOC_TRANSFER, transfer.pk, transfer.number or '', 'Ichki ko‘chirish',
            party=f'→ {transfer.destination.name}', unit_cost=line.unit_cost or None,
        )
        _apply_in(
            line.product_id, transfer.destination_id, transfer.transferred_at, line.qty, line.unit_cost,
            KardexLine.DOC_TRANSFER, transfer.pk, transfer.number or '', 'Ichki ko‘chirish',
            party=f'← {transfer.source.name}',
        )
    transfer.status = DocStatus.CONFIRMED
    transfer.confirmed_at = timezone.now()
    transfer.save(update_fields=['status', 'confirmed_at'])
    return transfer


@transaction.atomic
def confirm_stocktake(stocktake: Stocktake) -> Stocktake:
    if stocktake.status == DocStatus.CONFIRMED:
        return stocktake
    if period_locked(stocktake.taken_at):
        raise ValueError('Davr yopilgan')
    surplus = shortage = book = actual = ZERO
    for line in stocktake.lines.select_related('product'):
        diff = qty(line.actual_qty - line.book_qty)
        book += money(line.book_qty * line.unit_cost)
        actual += money(line.actual_qty * line.unit_cost)
        if diff > 0:
            amount = money(diff * line.unit_cost)
            surplus += amount
            line.surplus_amount = amount
            line.shortage_amount = ZERO
            _apply_in(
                line.product_id, stocktake.warehouse_id, stocktake.taken_at, diff, line.unit_cost,
                KardexLine.DOC_STOCKTAKE, stocktake.pk, stocktake.number or '', 'Inventarizatsiya (+)',
            )
        elif diff < 0:
            amount = money((-diff) * line.unit_cost)
            shortage += amount
            line.shortage_amount = amount
            line.surplus_amount = ZERO
            _apply_out(
                line.product_id, stocktake.warehouse_id, stocktake.taken_at, -diff,
                KardexLine.DOC_STOCKTAKE, stocktake.pk, stocktake.number or '', 'Inventarizatsiya (−)',
                unit_cost=line.unit_cost,
            )
        else:
            line.surplus_amount = line.shortage_amount = ZERO
        line.save(update_fields=['surplus_amount', 'shortage_amount'])
    stocktake.surplus_total = surplus
    stocktake.shortage_total = shortage
    stocktake.book_total = book
    stocktake.actual_total = actual
    stocktake.status = DocStatus.CONFIRMED
    stocktake.confirmed_at = timezone.now()
    stocktake.save()
    return stocktake


@transaction.atomic
def confirm_opening(opening: OpeningBalance) -> OpeningBalance:
    if opening.status == DocStatus.CONFIRMED:
        return opening
    when = timezone.make_aware(datetime.combine(opening.as_of, datetime.min.time().replace(hour=8)))
    if period_locked(when):
        raise ValueError('Davr yopilgan')
    for line in opening.lines.select_related('product'):
        _apply_in(
            line.product_id, opening.warehouse_id, when, line.qty, line.unit_cost,
            KardexLine.DOC_OPENING, opening.pk, opening.number or '', 'Boshlang‘ich qoldiq',
            activity_id=opening.activity_id,
        )
    opening.status = DocStatus.CONFIRMED
    opening.confirmed_at = timezone.now()
    opening.save(update_fields=['status', 'confirmed_at'])
    return opening


def period_movement_totals(year: int, month: int, warehouse_id: int | None = None, activity_id: int | None = None):
    """Opening / in / out / closing for balance table rows."""
    from calendar import monthrange
    from django.utils.timezone import make_aware

    start = make_aware(datetime(year, month, 1, 0, 0, 0))
    last = monthrange(year, month)[1]
    end = make_aware(datetime(year, month, last, 23, 59, 59))

    qs = KardexLine.objects.all()
    if warehouse_id:
        qs = qs.filter(warehouse_id=warehouse_id)
    if activity_id:
        qs = qs.filter(Q(activity_id=activity_id) | Q(activity__isnull=True))

    # Per product+warehouse aggregate
    keys = qs.values_list('product_id', 'warehouse_id').distinct()
    rows = []
    for product_id, wh_id in keys:
        lines = qs.filter(product_id=product_id, warehouse_id=wh_id)
        before = lines.filter(occurred_at__lt=start).order_by('-occurred_at', '-id').first()
        open_qty = before.balance_qty if before else ZERO
        open_cost = before.balance_cost if before else ZERO
        period = lines.filter(occurred_at__gte=start, occurred_at__lte=end)
        agg = period.aggregate(qin=Sum('qty_in'), qout=Sum('qty_out'), ain=Sum('amount'))
        q_in = qty(agg['qin'] or 0)
        q_out = qty(agg['qout'] or 0)
        after = period.order_by('-occurred_at', '-id').first() or before
        close_qty = after.balance_qty if after else ZERO
        close_cost = after.balance_cost if after else ZERO
        if open_qty == 0 and q_in == 0 and q_out == 0 and close_qty == 0:
            continue
        rows.append({
            'product_id': product_id,
            'warehouse_id': wh_id,
            'open_qty': open_qty,
            'open_cost': open_cost,
            'qty_in': q_in,
            'qty_out': q_out,
            'close_qty': close_qty,
            'close_cost': close_cost,
        })
    return rows
