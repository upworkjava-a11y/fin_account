"""TMZ module views — shell, lists, create/confirm flows."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import json

from django.contrib import messages
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from core.i18n_labels import resolve_lang

from .access import guest_stop
from . import excel_io
from .labels import labels_for
from .models import (
    ActivityType,
    DocStatus,
    Issue,
    IssueLine,
    KardexLine,
    Nomenclature,
    OpeningBalance,
    OpeningBalanceLine,
    PeriodLock,
    Receipt,
    ReceiptExtraCost,
    ReceiptLine,
    StockBalance,
    Stocktake,
    StocktakeLine,
    TransferLine,
    Warehouse,
    WarehouseTransfer,
)
from . import pdfs as tmz_pdfs
from .seed import ensure_demo
from .services import (
    confirm_issue,
    confirm_opening,
    confirm_receipt,
    confirm_stocktake,
    confirm_transfer,
    money,
    next_number,
    period_locked,
    period_movement_totals,
    qty,
)


MONTHS_UZ = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr']
MONTHS_RU = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']
MONTHS_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

WRITEOFF_REASONS = [
    'Yaroqsiz / Brak',
    'Yaroqlilik muddati o‘tgan',
    'Korxonaning o‘z xo‘jalik ehtiyojlari uchun',
    'Reklama va namuna uchun',
    'Tabiiy kamayish me’yori doirasida',
    'Tabiiy kamayish me’yoridan ortiqcha kamomad',
    'Inventarizatsiyada aniqlangan kamomad',
    'Qabul qilish vaqtida aniqlangan kamomad',
    'O‘g‘irlik / Talon-toroj',
    'Favqulodda holatlar',
    'Boshqa sabablar',
]


def _e(request):
    return labels_for(resolve_lang(request))


def _months(lang):
    return {'ru': MONTHS_RU, 'en': MONTHS_EN}.get(lang[:2], MONTHS_UZ)


def _period(request):
    now = timezone.now()
    try:
        year = int(request.GET.get('year') or now.year)
    except ValueError:
        year = now.year
    try:
        month = int(request.GET.get('month') or now.month)
    except ValueError:
        month = now.month
    month = max(1, min(12, month))
    activity_id = request.GET.get('activity') or ''
    return year, month, activity_id


def _shell(request, tab: str) -> dict:
    ensure_demo()
    lang = resolve_lang(request)
    e = _e(request)
    year, month, activity_id = _period(request)
    activities = list(ActivityType.objects.filter(active=True))
    years = list(range(now_year() - 2, now_year() + 1))
    qs = request.GET.copy()
    months = []
    for i, name in enumerate(_months(lang), start=1):
        q = qs.copy()
        q['month'] = str(i)
        q['year'] = str(year)
        months.append({'n': i, 'name': name, 'active': i == month, 'url': f'?{q.urlencode()}'})
    tabs = [
        ('nom', e['tab_nom'], 'tmz_nomenclature', 'file-text'),
        ('bal', e['tab_bal'], 'tmz_balances', 'package'),
        ('in', e['tab_in'], 'tmz_receipts', 'arrow-down-left'),
        ('out', e['tab_out'], 'tmz_issues', 'arrow-up-right'),
        ('wh', e['tab_wh'], 'tmz_warehouses', 'warehouse'),
        ('inv', e['tab_inv'], 'tmz_stocktakes', 'file-check'),
        ('mov', e['tab_mov'], 'tmz_movements', 'trending-up'),
    ]
    tab_items = []
    for key, label, url_name, icon in tabs:
        q = f'?year={year}&month={month}'
        if activity_id:
            q += f'&activity={activity_id}'
        tab_items.append({
            'key': key, 'label': label, 'icon': icon,
            'active': key == tab, 'url': reverse(url_name) + q,
        })
    locked = PeriodLock.objects.filter(year=year, month=month, locked=True).exists()
    return {
        'e': e,
        'tab': tab,
        'tmz_tabs': tab_items,
        'tmz_months': months,
        'tmz_year': year,
        'tmz_month': month,
        'tmz_years': years,
        'tmz_activities': activities,
        'tmz_activity': activity_id,
        'tmz_period_locked': locked,
        'period_q': f'year={year}&month={month}' + (f'&activity={activity_id}' if activity_id else ''),
    }


def now_year():
    return timezone.now().year


def _dec(raw, default='0'):
    try:
        return money(raw if raw not in (None, '') else default)
    except (InvalidOperation, TypeError):
        return money(default)


def _status_badge(status: str, e: dict) -> dict:
    mapping = {
        DocStatus.DRAFT: ('draft', 'muted'),
        DocStatus.PENDING_ACTIVITY: ('pending_activity', 'bad'),
        DocStatus.CONFIRMED: ('confirmed', 'ok'),
        DocStatus.IN_PROGRESS: ('in_progress', 'warn'),
    }
    key, tone = mapping.get(status, ('draft', 'muted'))
    return {'label': e.get(key, status), 'tone': tone}


# ---------- Tabs ----------

@require_safe
def tmz_registry(request):
    return redirect('tmz_balances')


@require_safe
def tmz_nomenclature(request):
    ctx = _shell(request, 'nom')
    e = ctx['e']
    qs = Nomenclature.objects.all()
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(mxik__icontains=q) | Q(sku__icontains=q) | Q(barcode__icontains=q))
    item_type = request.GET.get('type') or ''
    if item_type:
        qs = qs.filter(item_type=item_type)
    status = request.GET.get('status') or ''
    if status == 'active':
        qs = qs.filter(active=True)
    elif status == 'inactive':
        qs = qs.filter(active=False)
    type_labels = {
        'raw': 'Xomashyo', 'goods': 'Tovar', 'finished': 'Tayyor mahsulot', 'service': 'Xizmat',
    }
    rows = []
    for i, item in enumerate(qs, start=1):
        rows.append({
            'n': i, 'obj': item,
            'type_label': type_labels.get(item.item_type, item.item_type),
            'type_tone': {'raw': 'info', 'goods': 'warning', 'finished': 'success', 'service': 'neutral'}.get(item.item_type, 'neutral'),
        })
    ctx.update({'rows': rows, 'q': q, 'filter_type': item_type, 'filter_status': status, 'total': len(rows)})
    return render(request, 'inventory/nomenclature.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_nomenclature_save(request):
    e = _e(request)
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_nomenclature')
        if blocked:
            return blocked
        pk = request.POST.get('id') or ''
        obj = Nomenclature.objects.filter(pk=pk).first() if pk else Nomenclature()
        obj.item_type = request.POST.get('item_type') or Nomenclature.TYPE_GOODS
        obj.name = (request.POST.get('name') or '').strip()
        obj.note = (request.POST.get('note') or '').strip()
        obj.mxik = (request.POST.get('mxik') or '').strip()
        obj.mxik_unit_code = (request.POST.get('mxik_unit_code') or '').strip()
        obj.barcode = (request.POST.get('barcode') or '').strip()
        obj.sku = (request.POST.get('sku') or '').strip()
        obj.unit = (request.POST.get('unit') or 'dona').strip()
        obj.gl_account = (request.POST.get('gl_account') or '').strip()
        obj.vat_rate = _dec(request.POST.get('vat_rate'), '12')
        obj.min_qty = qty(request.POST.get('min_qty') or 0)
        obj.active = request.POST.get('active') == 'on'
        if not obj.name:
            messages.error(request, 'Nom majburiy')
            return redirect('tmz_nomenclature')
        obj.save()
        messages.success(request, e['save_card'])
        return redirect('tmz_nomenclature')
    return redirect('tmz_nomenclature')


@require_safe
def tmz_balances(request):
    ctx = _shell(request, 'bal')
    e = ctx['e']
    year, month, activity_id = ctx['tmz_year'], ctx['tmz_month'], ctx['tmz_activity']
    wh_id = request.GET.get('warehouse') or ''
    view = request.GET.get('view') or 'table'
    q = (request.GET.get('q') or '').strip()
    totals = period_movement_totals(year, month, int(wh_id) if wh_id.isdigit() else None, int(activity_id) if str(activity_id).isdigit() else None)
    products = {p.pk: p for p in Nomenclature.objects.filter(pk__in=[r['product_id'] for r in totals])}
    warehouses = {w.pk: w for w in Warehouse.objects.filter(pk__in=[r['warehouse_id'] for r in totals])}
    rows = []
    for i, r in enumerate(totals, start=1):
        p = products.get(r['product_id'])
        w = warehouses.get(r['warehouse_id'])
        if not p or not w:
            continue
        if q and q.lower() not in (p.name + p.mxik).lower():
            continue
        rows.append({
            'n': i, 'product': p, 'warehouse': w,
            'open': r['open_qty'], 'qin': r['qty_in'], 'qout': r['qty_out'],
            'close': r['close_qty'], 'cost': r['close_cost'],
        })
    feed = []
    if view == 'feed':
        kq = KardexLine.objects.select_related('product', 'warehouse').order_by('-occurred_at', '-id')[:100]
        if wh_id.isdigit():
            kq = kq.filter(warehouse_id=int(wh_id))
        feed = list(kq)
    kardex_id = request.GET.get('kardex')
    kardex = []
    kardex_product = None
    if kardex_id and kardex_id.isdigit():
        kardex_product = Nomenclature.objects.filter(pk=kardex_id).first()
        if kardex_product:
            kardex = list(
                KardexLine.objects.filter(product=kardex_product).select_related('warehouse').order_by('-occurred_at', '-id')[:50]
            )
    ctx.update({
        'rows': rows, 'view': view, 'q': q, 'wh_id': wh_id,
        'warehouses': Warehouse.objects.filter(active=True),
        'feed': feed, 'kardex': kardex, 'kardex_product': kardex_product,
        'total': len(rows),
    })
    return render(request, 'inventory/balances.html', ctx)


@require_safe
def tmz_receipts(request):
    ctx = _shell(request, 'in')
    e = ctx['e']
    year, month = ctx['tmz_year'], ctx['tmz_month']
    qs = Receipt.objects.filter(receipt_date__year=year, receipt_date__month=month).prefetch_related('lines__product')
    status = request.GET.get('status') or ''
    if status:
        qs = qs.filter(status=status)
    kind = request.GET.get('kind') or ''
    if kind:
        qs = qs.filter(kind=kind)
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(
            Q(number__icontains=q) | Q(counterparty_name__icontains=q) | Q(lines__product__name__icontains=q) | Q(lines__product__mxik__icontains=q)
        ).distinct()
    kind_labels = {'ehf': 'EHF orqali', 'cash': 'Naqd xarid', 'production': 'Ishlab chiqarish', 'other': 'Boshqa'}
    rows = []
    for i, doc in enumerate(qs, start=1):
        line = doc.lines.first()
        rows.append({
            'n': i, 'doc': doc,
            'kind_label': kind_labels.get(doc.kind, doc.kind),
            'product': line.product if line else None,
            'qty': line.qty if line else '',
            'warehouse': (line.warehouse if line and line.warehouse_id else None) or doc.warehouse,
            'badge': _status_badge(doc.status, e),
        })
    total_sum = qs.aggregate(s=Sum('total_gross'))['s'] or 0
    ctx.update({'rows': rows, 'total': len(rows), 'total_sum': total_sum, 'q': q, 'filter_status': status, 'filter_kind': kind})
    return render(request, 'inventory/receipts.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_receipt_create(request):
    ctx = _shell(request, 'in')
    e = ctx['e']
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_receipts')
        if blocked:
            return blocked
        action = request.POST.get('action') or 'draft'
        activities = list(ActivityType.objects.filter(active=True))
        activity_id = request.POST.get('activity') or ''
        activity = ActivityType.objects.filter(pk=activity_id).first() if activity_id else None
        if not activity and len(activities) == 1:
            activity = activities[0]
        wh = Warehouse.objects.filter(pk=request.POST.get('warehouse') or 0).first()
        try:
            rdate = date.fromisoformat(request.POST.get('receipt_date') or str(timezone.now().date()))
        except ValueError:
            rdate = timezone.now().date()
        receipt = Receipt.objects.create(
            number=next_number('KR', rdate.year),
            receipt_date=rdate,
            kind=request.POST.get('kind') or Receipt.KIND_EHF,
            status=DocStatus.DRAFT,
            activity=activity,
            counterparty_name=(request.POST.get('counterparty_name') or '').strip(),
            stir=(request.POST.get('stir') or '').strip(),
            doc_number=(request.POST.get('doc_number') or '').strip(),
            payment_type=(request.POST.get('payment_type') or '').strip(),
            warehouse=wh,
            note=(request.POST.get('note') or '').strip(),
            power_of_attorney=request.POST.get('poa') == 'on',
            poa_number=(request.POST.get('poa_number') or '').strip(),
            poa_pinfl=(request.POST.get('poa_pinfl') or '').strip(),
            poa_name=(request.POST.get('poa_name') or '').strip(),
        )
        names = request.POST.getlist('line_product')
        qtys = request.POST.getlist('line_qty')
        prices = request.POST.getlist('line_price')
        wh_ids = request.POST.getlist('line_warehouse')
        total_net = total_vat = total_gross = Decimal('0')
        for i, name in enumerate(names):
            name = (name or '').strip()
            if not name:
                continue
            product = Nomenclature.objects.filter(name=name).first()
            if not product:
                product = Nomenclature.objects.create(name=name, item_type=Nomenclature.TYPE_GOODS, unit='dona')
            qv = qty(qtys[i] if i < len(qtys) else 0)
            pv = money(prices[i] if i < len(prices) else 0)
            vat = money(qv * pv * Decimal('0.12'))
            tot = money(qv * pv + vat)
            line_wh = Warehouse.objects.filter(pk=wh_ids[i] if i < len(wh_ids) else 0).first() or wh
            ReceiptLine.objects.create(
                receipt=receipt, product=product, warehouse=line_wh,
                qty=qv, price=pv, vat_rate=Decimal('12'), vat_amount=vat, total=tot, unit_cost=pv,
            )
            total_net += money(qv * pv)
            total_vat += vat
            total_gross += tot
        # Extra cost
        if request.POST.get('extra_amount'):
            ReceiptExtraCost.objects.create(
                receipt=receipt,
                cost_type=(request.POST.get('extra_type') or 'Transport').strip(),
                counterparty_name=(request.POST.get('extra_party') or '').strip(),
                doc_number=(request.POST.get('extra_doc') or '').strip(),
                amount=money(request.POST.get('extra_amount')),
                alloc_method=request.POST.get('extra_alloc') or ReceiptExtraCost.ALLOC_VALUE,
            )
        receipt.total_net = total_net
        receipt.total_vat = total_vat
        receipt.total_gross = total_gross
        receipt.save()
        if action == 'confirm':
            try:
                confirm_receipt(receipt)
                messages.success(request, e['confirm_receipt'])
            except ValueError as err:
                messages.error(request, str(err))
        else:
            messages.success(request, e['save_draft'])
        return redirect('tmz_receipts')
    ctx.update({
        'warehouses': Warehouse.objects.filter(active=True),
        'products': Nomenclature.objects.filter(active=True),
        'activities': ActivityType.objects.filter(active=True),
        'today': timezone.now().date().isoformat(),
    })
    return render(request, 'inventory/receipt_form.html', ctx)


@require_POST
def tmz_receipt_confirm_activity(request):
    blocked = guest_stop(request, 'tmz_receipts')
    if blocked:
        return blocked
    e = _e(request)
    ids = request.POST.getlist('ids')
    activity = ActivityType.objects.filter(pk=request.POST.get('activity') or 0).first()
    if not activity:
        messages.error(request, e['pending_activity'])
        return redirect('tmz_receipts')
    for pk in ids:
        receipt = Receipt.objects.filter(pk=pk, status=DocStatus.PENDING_ACTIVITY).first()
        if not receipt:
            continue
        receipt.activity = activity
        receipt.save(update_fields=['activity', 'updated_at'])
        try:
            confirm_receipt(receipt)
        except ValueError as err:
            messages.error(request, str(err))
    messages.success(request, e['confirm_receipt'])
    return redirect('tmz_receipts')


@require_safe
def tmz_issues(request):
    ctx = _shell(request, 'out')
    e = ctx['e']
    year, month = ctx['tmz_year'], ctx['tmz_month']
    qs = Issue.objects.filter(issued_at__year=year, issued_at__month=month).prefetch_related('lines__product')
    kind = request.GET.get('kind') or ''
    if kind:
        qs = qs.filter(kind=kind)
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(counterparty_name__icontains=q)).distinct()
    kind_labels = {
        'sale': 'Sotuvga', 'writeoff': 'Hisobdan chiqarish', 'production': 'Ishlab chiqarishga',
        'return': 'Vozvrat', 'shortage': 'Kamomad',
    }
    rows = []
    for i, doc in enumerate(qs, start=1):
        line = doc.lines.first()
        rows.append({
            'n': i, 'doc': doc,
            'kind_label': kind_labels.get(doc.kind, doc.kind),
            'kind_tone': {'sale': 'success', 'production': 'info', 'writeoff': 'warning', 'return': 'neutral', 'shortage': 'danger'}.get(doc.kind, 'neutral'),
            'product': line.product if line else None,
            'qty': line.qty if line else '',
            'badge': _status_badge(doc.status, e),
        })
    total_sum = qs.aggregate(s=Sum('total_sale'))['s'] or qs.aggregate(s=Sum('total_cost'))['s'] or 0
    ctx.update({'rows': rows, 'total': len(rows), 'total_sum': total_sum, 'q': q, 'filter_kind': kind})
    return render(request, 'inventory/issues.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_issue_create(request):
    ctx = _shell(request, 'out')
    e = ctx['e']
    kind = request.GET.get('kind') or request.POST.get('kind') or Issue.KIND_SALE
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_issues')
        if blocked:
            return blocked
        action = request.POST.get('action') or 'draft'
        wh = get_object_or_404(Warehouse, pk=request.POST.get('warehouse') or 0)
        activity = ActivityType.objects.filter(pk=request.POST.get('activity') or 0).first()
        raw_dt = request.POST.get('issued_at') or ''
        try:
            issued_at = timezone.make_aware(datetime.fromisoformat(raw_dt)) if raw_dt else timezone.now()
        except ValueError:
            issued_at = timezone.now()
        issue = Issue.objects.create(
            number=next_number('CH', issued_at.year),
            issued_at=issued_at,
            kind=kind,
            status=DocStatus.DRAFT,
            activity=activity,
            warehouse=wh,
            counterparty_name=(request.POST.get('counterparty_name') or '').strip(),
            stir=(request.POST.get('stir') or '').strip(),
            contract_number=(request.POST.get('contract_number') or '').strip(),
            sale_type=request.POST.get('sale_type') or '',
            power_of_attorney=request.POST.get('poa') == 'on',
            poa_number=(request.POST.get('poa_number') or '').strip(),
            poa_date=_parse_date(request.POST.get('poa_date')),
            poa_pinfl=(request.POST.get('poa_pinfl') or '').strip(),
            poa_name=(request.POST.get('poa_name') or '').strip(),
            writeoff_reason=request.POST.get('writeoff_reason') or '',
            commission=(request.POST.get('commission') or '').strip(),
            production_shop=(request.POST.get('production_shop') or '').strip(),
            production_receiver=(request.POST.get('production_receiver') or '').strip(),
            production_order=(request.POST.get('production_order') or '').strip(),
            return_reason=(request.POST.get('return_reason') or '').strip(),
            shortage_reason=(request.POST.get('shortage_reason') or '').strip(),
            guilty_status=request.POST.get('guilty_status') or '',
            stocktake_ref=(request.POST.get('stocktake_ref') or '').strip(),
            note=(request.POST.get('note') or '').strip(),
        )
        if request.POST.get('source_receipt'):
            issue.source_receipt = Receipt.objects.filter(pk=request.POST.get('source_receipt')).first()
            issue.save(update_fields=['source_receipt'])
        names = request.POST.getlist('line_product')
        qtys = request.POST.getlist('line_qty')
        markups = request.POST.getlist('line_markup')
        total_cost = total_sale = total_vat = Decimal('0')
        for i, name in enumerate(names):
            name = (name or '').strip()
            if not name:
                continue
            product = Nomenclature.objects.filter(name=name).first()
            if not product:
                continue
            bal = StockBalance.objects.filter(product=product, warehouse=wh).first()
            unit = bal.unit_cost if bal else Decimal('0')
            qv = qty(qtys[i] if i < len(qtys) else 0)
            markup = _dec(markups[i] if i < len(markups) else 0)
            sale_price = money(unit * (1 + markup / Decimal('100'))) if kind == Issue.KIND_SALE else unit
            delivery = money(qv * sale_price)
            vat = money(delivery * Decimal('0.12')) if kind in (Issue.KIND_SALE, Issue.KIND_RETURN) else Decimal('0')
            tot = money(delivery + vat) if kind in (Issue.KIND_SALE, Issue.KIND_RETURN) else money(qv * unit)
            IssueLine.objects.create(
                issue=issue, product=product, qty=qv, book_qty=bal.qty if bal else 0,
                unit_cost=unit, markup_pct=markup, sale_price=sale_price,
                delivery=delivery, vat_rate=Decimal('12'), vat_amount=vat, total=tot,
            )
            total_cost += money(qv * unit)
            total_sale += tot
            total_vat += vat
        issue.total_cost = total_cost
        issue.total_sale = total_sale
        issue.total_vat = total_vat
        issue.total_profit = money(total_sale - total_vat - total_cost) if kind == Issue.KIND_SALE else Decimal('0')
        issue.save()
        if action == 'confirm':
            try:
                confirm_issue(issue)
                messages.success(request, e['confirm_issue'])
            except ValueError as err:
                messages.error(request, str(err))
        else:
            messages.success(request, e['save_draft'])
        return redirect('tmz_issues')
    ctx.update({
        'kind': kind,
        'warehouses': Warehouse.objects.filter(active=True),
        'products': Nomenclature.objects.filter(active=True),
        'activities': ActivityType.objects.filter(active=True),
        'receipts': Receipt.objects.filter(status=DocStatus.CONFIRMED).order_by('-receipt_date')[:50],
        'writeoff_reasons': WRITEOFF_REASONS,
        'now': timezone.now().strftime('%Y-%m-%dT%H:%M'),
        'balances_json': json.dumps(_balances_map(), ensure_ascii=False),
        'products_json': json.dumps([
            {'name': p.name, 'unit': p.unit, 'vat': float(p.vat_rate)}
            for p in Nomenclature.objects.filter(active=True)
        ], ensure_ascii=False),
    })
    return render(request, 'inventory/issue_form.html', ctx)


def _balances_map():
    data = {}
    for b in StockBalance.objects.select_related('product'):
        data.setdefault(b.product.name, {})[str(b.warehouse_id)] = {
            'qty': float(b.qty), 'unit': float(b.unit_cost),
        }
    return data


def _parse_date(raw):
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


@require_safe
def tmz_warehouses(request):
    ctx = _shell(request, 'wh')
    e = ctx['e']
    type_labels = {
        'main': 'Asosiy ombor',
        'production': 'Ishlab chiqarish ombori (Sex)',
        'retail': "Savdo do‘koni (Chakana nuqta)",
        'finished': 'Tayyor mahsulotlar ombori',
        'customs': 'Bojxona ombori',
        'other': 'Boshqa',
    }
    rows = []
    for i, wh in enumerate(Warehouse.objects.all(), start=1):
        sku = StockBalance.objects.filter(warehouse=wh, qty__gt=0).count()
        value = StockBalance.objects.filter(warehouse=wh).aggregate(s=Sum('total_cost'))['s'] or 0
        rows.append({
            'n': i, 'wh': wh, 'type_label': type_labels.get(wh.warehouse_type, wh.warehouse_type),
            'sku': sku, 'value': value,
            'mjs': wh.responsible.full_name if wh.responsible_id else (wh.responsible_title or '—'),
        })
    transfers = []
    for t in WarehouseTransfer.objects.select_related('source', 'destination').prefetch_related('lines__product')[:50]:
        line = t.lines.first()
        transfers.append({
            't': t,
            'products': f'{line.product.name} ({line.qty})' if line else '—',
            'badge': _status_badge(t.status, e),
        })
    ctx.update({'rows': rows, 'transfers': transfers, 'type_choices': Warehouse.TYPE_CHOICES, 'type_labels': type_labels})
    return render(request, 'inventory/warehouses.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_warehouse_save(request):
    e = _e(request)
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_warehouses')
        if blocked:
            return blocked
        pk = request.POST.get('id') or ''
        obj = Warehouse.objects.filter(pk=pk).first() if pk else Warehouse()
        if not obj.code:
            n = Warehouse.objects.count() + 1
            obj.code = f'OMB-{n:02d}'
        obj.name = (request.POST.get('name') or '').strip()
        obj.warehouse_type = request.POST.get('warehouse_type') or Warehouse.TYPE_OTHER
        obj.gl_account = (request.POST.get('gl_account') or '').strip()
        obj.responsible_title = (request.POST.get('responsible_title') or '').strip()
        obj.responsible_pinfl = (request.POST.get('responsible_pinfl') or '').strip()
        obj.contract_number = (request.POST.get('contract_number') or '').strip()
        obj.contract_date = _parse_date(request.POST.get('contract_date'))
        obj.address = (request.POST.get('address') or '').strip()
        obj.phone = (request.POST.get('phone') or '').strip()
        obj.note = (request.POST.get('note') or '').strip()
        obj.active = request.POST.get('active') == 'on'
        if not obj.name:
            messages.error(request, 'Ombor nomi majburiy')
            return redirect('tmz_warehouses')
        obj.save()
        messages.success(request, e['save_wh'])
    return redirect('tmz_warehouses')


@require_http_methods(['GET', 'POST'])
def tmz_transfer_create(request):
    ctx = _shell(request, 'wh')
    e = ctx['e']
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_warehouses')
        if blocked:
            return blocked
        action = request.POST.get('action') or 'draft'
        source = get_object_or_404(Warehouse, pk=request.POST.get('source') or 0)
        dest = get_object_or_404(Warehouse, pk=request.POST.get('destination') or 0)
        raw_dt = request.POST.get('transferred_at') or ''
        try:
            when = timezone.make_aware(datetime.fromisoformat(raw_dt)) if raw_dt else timezone.now()
        except ValueError:
            when = timezone.now()
        transfer = WarehouseTransfer.objects.create(
            number=next_number('IK', when.year),
            transferred_at=when,
            source=source,
            destination=dest,
            note=(request.POST.get('note') or '').strip(),
            handed_by=(request.POST.get('handed_by') or '').strip(),
            received_by=(request.POST.get('received_by') or '').strip(),
        )
        names = request.POST.getlist('line_product')
        qtys = request.POST.getlist('line_qty')
        total = Decimal('0')
        for i, name in enumerate(names):
            product = Nomenclature.objects.filter(name=(name or '').strip()).first()
            if not product:
                continue
            bal = StockBalance.objects.filter(product=product, warehouse=source).first()
            unit = bal.unit_cost if bal else Decimal('0')
            qv = qty(qtys[i] if i < len(qtys) else 0)
            line_total = money(qv * unit)
            TransferLine.objects.create(transfer=transfer, product=product, qty=qv, unit_cost=unit, total=line_total)
            total += line_total
        transfer.total_cost = total
        transfer.save(update_fields=['total_cost'])
        if action == 'confirm':
            try:
                confirm_transfer(transfer)
                messages.success(request, e['confirm_transfer'])
            except ValueError as err:
                messages.error(request, str(err))
        else:
            messages.success(request, e['save_draft'])
        return redirect('tmz_warehouses')
    ctx.update({
        'warehouses': Warehouse.objects.filter(active=True),
        'products': Nomenclature.objects.filter(active=True),
        'now': timezone.now().strftime('%Y-%m-%dT%H:%M'),
    })
    return render(request, 'inventory/transfer_form.html', ctx)


@require_safe
def tmz_stocktakes(request):
    ctx = _shell(request, 'inv')
    e = ctx['e']
    year, month = ctx['tmz_year'], ctx['tmz_month']
    qs = Stocktake.objects.filter(taken_at__year=year, taken_at__month=month).select_related('warehouse')
    rows = []
    for doc in qs:
        rows.append({
            'doc': doc,
            'sku_count': doc.lines.count(),
            'mjs': doc.warehouse.responsible_title or '—',
            'badge': _status_badge(doc.status, e),
        })
    ctx.update({'rows': rows, 'total': len(rows)})
    return render(request, 'inventory/stocktakes.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_stocktake_create(request):
    ctx = _shell(request, 'inv')
    e = ctx['e']
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_stocktakes')
        if blocked:
            return blocked
        action = request.POST.get('action') or 'draft'
        wh = get_object_or_404(Warehouse, pk=request.POST.get('warehouse') or 0)
        raw_dt = request.POST.get('taken_at') or ''
        try:
            when = timezone.make_aware(datetime.fromisoformat(raw_dt)) if raw_dt else timezone.now()
        except ValueError:
            when = timezone.now()
        st = Stocktake.objects.create(
            number=next_number('INV', when.year),
            taken_at=when,
            warehouse=wh,
            basis=(request.POST.get('basis') or '').strip(),
            chair=(request.POST.get('chair') or '').strip(),
            members=(request.POST.get('members') or '').strip(),
            status=DocStatus.IN_PROGRESS if action == 'draft' else DocStatus.DRAFT,
        )
        pids = request.POST.getlist('line_product_id')
        actuals = request.POST.getlist('line_actual')
        comments = request.POST.getlist('line_comment')
        for i, pid in enumerate(pids):
            product = Nomenclature.objects.filter(pk=pid).first()
            if not product:
                continue
            bal = StockBalance.objects.filter(product=product, warehouse=wh).first()
            book = bal.qty if bal else Decimal('0')
            unit = bal.unit_cost if bal else Decimal('0')
            actual = qty(actuals[i] if i < len(actuals) else book)
            diff = actual - book
            StocktakeLine.objects.create(
                stocktake=st, product=product,
                book_qty=book, actual_qty=actual, unit_cost=unit,
                shortage_amount=money((-diff) * unit) if diff < 0 else 0,
                surplus_amount=money(diff * unit) if diff > 0 else 0,
                comment=(comments[i] if i < len(comments) else '') or '',
            )
        if action == 'confirm':
            try:
                confirm_stocktake(st)
                messages.success(request, e['confirm_stocktake'])
            except ValueError as err:
                messages.error(request, str(err))
        else:
            messages.success(request, e['save_progress'])
        return redirect('tmz_stocktakes')

    wh_id = request.GET.get('warehouse') or ''
    lines = []
    if wh_id.isdigit():
        for bal in StockBalance.objects.filter(warehouse_id=int(wh_id), qty__gt=0).select_related('product'):
            lines.append({'product': bal.product, 'book': bal.qty, 'unit': bal.unit_cost, 'actual': bal.qty})
    ctx.update({
        'warehouses': Warehouse.objects.filter(active=True),
        'wh_id': wh_id,
        'lines': lines,
        'now': timezone.now().strftime('%Y-%m-%dT%H:%M'),
    })
    return render(request, 'inventory/stocktake_form.html', ctx)


@require_safe
def tmz_movements(request):
    ctx = _shell(request, 'mov')
    year, month = ctx['tmz_year'], ctx['tmz_month']
    qs = KardexLine.objects.filter(occurred_at__year=year, occurred_at__month=month).select_related('product', 'warehouse').order_by('-occurred_at', '-id')
    wh_id = request.GET.get('warehouse') or ''
    if wh_id.isdigit():
        qs = qs.filter(warehouse_id=int(wh_id))
    ctx.update({
        'rows': list(qs[:200]),
        'warehouses': Warehouse.objects.filter(active=True),
        'wh_id': wh_id,
        'total': qs.count(),
    })
    return render(request, 'inventory/movements.html', ctx)


@require_http_methods(['GET', 'POST'])
def tmz_opening_create(request):
    ctx = _shell(request, 'bal')
    e = ctx['e']
    if request.method == 'POST':
        blocked = guest_stop(request, 'tmz_balances')
        if blocked:
            return blocked
        wh = get_object_or_404(Warehouse, pk=request.POST.get('warehouse') or 0)
        activity = ActivityType.objects.filter(pk=request.POST.get('activity') or 0).first()
        as_of = _parse_date(request.POST.get('as_of')) or timezone.now().date()
        opening = OpeningBalance.objects.create(
            number=next_number('BQ', as_of.year),
            as_of=as_of,
            warehouse=wh,
            activity=activity,
            note=(request.POST.get('note') or '').strip(),
        )
        names = request.POST.getlist('line_product')
        qtys = request.POST.getlist('line_qty')
        costs = request.POST.getlist('line_cost')
        for i, name in enumerate(names):
            product = Nomenclature.objects.filter(name=(name or '').strip()).first()
            if not product:
                continue
            qv = qty(qtys[i] if i < len(qtys) else 0)
            cv = money(costs[i] if i < len(costs) else 0)
            OpeningBalanceLine.objects.create(
                opening=opening, product=product, qty=qv, unit_cost=cv, total=money(qv * cv),
            )
        try:
            confirm_opening(opening)
            messages.success(request, e['add_opening'])
        except ValueError as err:
            messages.error(request, str(err))
        return redirect('tmz_balances')
    ctx.update({
        'warehouses': Warehouse.objects.filter(active=True),
        'products': Nomenclature.objects.filter(active=True),
        'activities': ActivityType.objects.filter(active=True),
        'today': timezone.now().date().isoformat(),
    })
    return render(request, 'inventory/opening_form.html', ctx)


# ---------- Excel ----------

def _xlsx_response(payload: bytes, filename: str) -> HttpResponse:
    response = HttpResponse(
        payload,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@require_safe
def tmz_excel_template(request, kind: str):
    if kind == 'nomenclature':
        return _xlsx_response(excel_io.nomenclature_template(), 'tmz_nomenclature_template.xlsx')
    if kind == 'receipts':
        return _xlsx_response(excel_io.receipt_template(), 'tmz_receipts_template.xlsx')
    return redirect('tmz_balances')


@require_safe
def tmz_excel_export(request, kind: str):
    year, month, activity_id = _period(request)
    if kind == 'nomenclature':
        return _xlsx_response(excel_io.nomenclature_export(Nomenclature.objects.all()), 'tmz_nomenclature.xlsx')
    if kind == 'receipts':
        qs = Receipt.objects.filter(receipt_date__year=year, receipt_date__month=month)
        return _xlsx_response(excel_io.receipts_export(qs), f'tmz_receipts_{year}_{month:02d}.xlsx')
    if kind == 'issues':
        qs = Issue.objects.filter(issued_at__year=year, issued_at__month=month)
        return _xlsx_response(excel_io.issues_export(qs), f'tmz_issues_{year}_{month:02d}.xlsx')
    if kind == 'balances':
        wh_id = request.GET.get('warehouse') or ''
        totals = period_movement_totals(
            year, month,
            int(wh_id) if wh_id.isdigit() else None,
            int(activity_id) if str(activity_id).isdigit() else None,
        )
        products = {p.pk: p for p in Nomenclature.objects.filter(pk__in=[r['product_id'] for r in totals])}
        warehouses = {w.pk: w for w in Warehouse.objects.filter(pk__in=[r['warehouse_id'] for r in totals])}
        rows = []
        for r in totals:
            p, w = products.get(r['product_id']), warehouses.get(r['warehouse_id'])
            if p and w:
                rows.append({
                    'product': p, 'warehouse': w,
                    'open': r['open_qty'], 'qin': r['qty_in'], 'qout': r['qty_out'],
                    'close': r['close_qty'], 'cost': r['close_cost'],
                })
        return _xlsx_response(excel_io.balances_export(rows), f'tmz_balances_{year}_{month:02d}.xlsx')
    return redirect('tmz_balances')


@require_http_methods(['POST'])
def tmz_excel_import(request, kind: str):
    blocked = guest_stop(request, 'tmz_nomenclature' if kind == 'nomenclature' else 'tmz_receipts')
    if blocked:
        return blocked
    upload = request.FILES.get('file')
    if not upload:
        messages.error(request, 'Fayl tanlanmagan')
        return redirect('tmz_nomenclature' if kind == 'nomenclature' else 'tmz_receipts')
    if kind == 'nomenclature':
        created, errors = excel_io.import_nomenclature(upload)
        messages.success(request, f'Import: {created} ta yangi kartochka')
        for err in errors[:5]:
            messages.warning(request, err)
        return redirect('tmz_nomenclature')
    if kind == 'receipts':
        activity = ActivityType.objects.filter(pk=request.POST.get('activity') or 0).first()
        created, errors = excel_io.import_receipts(upload, activity=activity)
        messages.success(request, f'Import: {created} ta kirim')
        for err in errors[:5]:
            messages.warning(request, err)
        return redirect('tmz_receipts')
    return redirect('tmz_balances')


# ---------- PDFs ----------

@require_safe
def tmz_pdf_transfer(request, pk: int):
    transfer = get_object_or_404(WarehouseTransfer, pk=pk)
    payload = tmz_pdfs.transfer_waybill(transfer)
    response = HttpResponse(payload, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{transfer.number or "transfer"}.pdf"'
    return response


@require_safe
def tmz_pdf_issue(request, pk: int):
    issue = get_object_or_404(Issue, pk=pk)
    payload = tmz_pdfs.issue_act(issue)
    response = HttpResponse(payload, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{issue.number or "issue"}.pdf"'
    return response


@require_safe
def tmz_pdf_stocktake(request, pk: int):
    stocktake = get_object_or_404(Stocktake, pk=pk)
    payload = tmz_pdfs.stocktake_act(stocktake)
    response = HttpResponse(payload, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{stocktake.number or "stocktake"}.pdf"'
    return response


# ---------- Period lock ----------

@require_POST
def tmz_period_lock(request):
    blocked = guest_stop(request, 'tmz_balances')
    if blocked:
        return blocked
    year, month, _ = _period(request)
    try:
        year = int(request.POST.get('year') or year)
        month = int(request.POST.get('month') or month)
    except ValueError:
        return redirect('tmz_balances')
    lock = request.POST.get('locked') == '1'
    obj, _ = PeriodLock.objects.get_or_create(year=year, month=month)
    obj.locked = lock
    obj.save(update_fields=['locked'])
    e = _e(request)
    messages.success(request, 'Davr yopildi' if lock else 'Davr ochildi')
    return redirect(f"{reverse('tmz_balances')}?year={year}&month={month}")


# Aliases kept for old sidebar / tests
tmz_inventory = tmz_stocktakes
