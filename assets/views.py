"""Asosiy vositalar pages and actions."""

from __future__ import annotations

import calendar
from datetime import date, datetime
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from core.i18n_labels import resolve_lang
from hr.models import Department, Employee
from inventory.models import Nomenclature, Warehouse

from .access import guest_stop
from .calc import free_figures, lease_totals, life_months, money, sale_figures, som, vat_of
from .excel_io import count_template, import_registry, registry_template, workbook_bytes
from .labels import MONTHS, labels_for
from .models import (
    ArchiveExit,
    ArchiveLine,
    AssetCount,
    AssetCountLine,
    FixedAsset,
    LeaseContract,
    Posting,
)
from .pdfs import act_pdf
from .seed import ensure_assets_seed
from .services import (
    ASSET_TYPES,
    DISPOSAL_TYPES,
    EXTRA_TYPES,
    SEED_DEPARTMENTS,
    SEED_PEOPLE,
    SOURCES,
    accounts_for,
    add_extra,
    commission,
    confirm_archive,
    confirm_modernization,
    dispose,
    next_inv,
    post_month,
    preview_month,
    refresh_cost,
    return_conservation,
    short_type,
    start_conservation,
)

TABS = [
    ('registry', 'tab_registry', 'asset_registry'),
    ('intake', 'tab_intake', 'asset_intake'),
    ('modern', 'tab_modern', 'asset_modern'),
    ('depr', 'tab_depr', 'asset_depreciation'),
    ('disposal', 'tab_disposal', 'asset_disposal'),
    ('lease', 'tab_lease', 'asset_leases'),
    ('inventory', 'tab_inventory', 'asset_inventory'),
    ('archive', 'tab_archive', 'asset_archive'),
]


def _lang(request):
    return resolve_lang(request)


def _a(request):
    return labels_for(_lang(request))


def _guard(request, name='asset_registry'):
    return guest_stop(request, reverse(name))


def _period(request):
    today = timezone.localdate()
    src = request.POST if request.method == 'POST' else request.GET
    try:
        year = int(src.get('year') or request.GET.get('year') or today.year)
    except ValueError:
        year = today.year
    try:
        month = int(src.get('month') or request.GET.get('month') or today.month)
    except ValueError:
        month = today.month
    if month < 1 or month > 12:
        month = today.month
    return year, month, today


def _shell(request, tab, with_months=False):
    ensure_assets_seed()
    lang = _lang(request)
    labels = labels_for(lang)
    year, month, today = _period(request)
    months = []
    if with_months:
        for idx, name in enumerate(MONTHS.get(lang, MONTHS['uz']), start=1):
            if idx < today.month and year == today.year or year < today.year:
                tone = 'past'
            elif idx > today.month and year == today.year or year > today.year:
                tone = 'future'
            else:
                tone = 'current'
            months.append({
                'n': idx, 'name': name, 'tone': tone, 'active': idx == month,
                'url': f'?year={year}&month={idx}',
            })
    tabs = []
    for key, label_key, url_name in TABS:
        tabs.append({'key': key, 'label': labels[label_key], 'url': reverse(url_name), 'active': key == tab})
    people = list(SEED_PEOPLE)
    for emp in Employee.objects.filter(status=Employee.STATUS_ACTIVE)[:80]:
        short = f'{emp.last_name[:1]}. {emp.first_name}' if emp.last_name else emp.full_name
        if emp.fio_short not in people:
            people.append(emp.fio_short)
        if short not in people:
            people.append(short)
    depts = list(SEED_DEPARTMENTS)
    for dep in Department.objects.filter(closed_at__isnull=True, is_none=False):
        if dep.name_uz not in depts:
            depts.append(dep.name_uz)
    return {
        'a': labels,
        'av_tabs': tabs,
        'av_months': months,
        'av_year': year,
        'av_month': month,
        'av_years': list(range(today.year - 2, today.year + 2)),
        'av_people': people,
        'av_departments': depts,
        'av_warehouses': Warehouse.objects.filter(active=True),
        'av_types': ASSET_TYPES,
        'av_sources': SOURCES,
        'av_extra_types': EXTRA_TYPES,
        'av_disposal_types': DISPOSAL_TYPES,
        'today': today,
    }


def _xlsx(filename, content):
    resp = HttpResponse(content, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


def _pdf(filename, content):
    resp = HttpResponse(content, content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


def _parse_date(value):
    if not value:
        return None
    for fmt in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _status_label(asset, labels):
    return {
        FixedAsset.STATUS_ACTIVE: labels['status_active'],
        FixedAsset.STATUS_FINISHED: labels['status_finished'],
        FixedAsset.STATUS_CONSERVED: labels['status_conserved'],
        FixedAsset.STATUS_WAREHOUSE: labels['status_warehouse'],
    }.get(asset.status, asset.status)


def _filters_open(request):
    return request.GET.get('filters') == '1' or any(
        request.GET.get(k) for k in ('type', 'account', 'department', 'mol', 'status', 'warehouse')
    )


def _registry_book(asset):
    later = Decimal('0')
    if asset.commissioned_on:
        for row in asset.modernizations.all():
            if row.confirmed and row.event_date and row.event_date >= asset.commissioned_on:
                later += row.amount
    prior = money(asset.modernization_total - later)
    if prior < 0:
        prior = Decimal('0')
    initial = money(asset.purchase_cost + later)
    residual = money(asset.residual - prior)
    if residual < 0:
        residual = asset.residual
    pct = Decimal('0')
    if initial:
        pct = (asset.accumulated / initial * Decimal('100')).quantize(Decimal('1'))
    return initial, residual, pct


def _filter_assets(qs, request):
    if request.GET.get('type'):
        qs = qs.filter(asset_type=request.GET['type'])
    if request.GET.get('account'):
        qs = qs.filter(gl_account=request.GET['account'])
    if request.GET.get('department'):
        qs = qs.filter(department=request.GET['department'])
    if request.GET.get('mol'):
        qs = qs.filter(mol_name=request.GET['mol'])
    if request.GET.get('status'):
        qs = qs.filter(status=request.GET['status'])
    if request.GET.get('warehouse'):
        qs = qs.filter(warehouse_id=request.GET['warehouse'])
    return qs


@require_safe
def asset_registry(request):
    ctx = _shell(request, 'registry', with_months=True)
    qs = FixedAsset.objects.filter(status__in=[
        FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED,
    ])
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(inv_number__icontains=q) | Q(mxik__icontains=q))
    qs = _filter_assets(qs, request)
    year, month, _today = _period(request)
    month_end = date(year, month, calendar.monthrange(year, month)[1])
    qs = qs.filter(Q(commissioned_on__isnull=True) | Q(commissioned_on__lte=month_end))
    rows = []
    initial = residual = Decimal('0')
    for asset in qs.prefetch_related('modernizations'):
        book_initial, book_residual, pct = _registry_book(asset)
        rows.append({
            'obj': asset, 'type': short_type(asset.asset_type), 'pct': pct,
            'status': _status_label(asset, ctx['a']),
            'initial': book_initial, 'residual': book_residual,
        })
        initial += book_initial
        residual += book_residual
    if request.GET.get('export') == '1':
        return _xlsx('reestr.xlsx', workbook_bytes('Reestr', [
            'Inventar', 'MXIK', 'Nomi', 'Turi', 'Schyot', 'Boshlangich', 'Qoldiq', 'Bolim', 'MOL', 'Holati',
        ], [
            [r['obj'].inv_number, r['obj'].mxik, r['obj'].name, r['type'], r['obj'].gl_account,
             r['initial'], r['residual'], r['obj'].department, r['obj'].mol_name, r['status']]
            for r in rows
        ]))
    accounts = sorted({a.gl_account for a in FixedAsset.objects.exclude(gl_account='')})
    ctx.update({
        'rows': rows, 'q': q, 'filters_open': request.GET.get('filters') == '1' or any(
            request.GET.get(k) for k in ('type', 'account', 'department', 'mol', 'status')
        ),
        'accounts': accounts, 'total_initial': initial, 'total_residual': residual,
        'get': request.GET, 'filters_open': _filters_open(request),
    })
    return render(request, 'assets/registry.html', ctx)


@require_http_methods(['GET', 'POST'])
def asset_registry_upload(request):
    blocked = _guard(request)
    if blocked:
        return blocked
    if request.method == 'POST' and request.FILES.get('file'):
        created = import_registry(request.FILES['file'])
        messages.success(request, f'{created} ta qator yuklandi.')
    return redirect('asset_registry')


@require_safe
def asset_registry_template(request):
    return _xlsx('reestr-shablon.xlsx', registry_template())


@require_http_methods(['GET', 'POST'])
def asset_card(request, pk):
    asset = get_object_or_404(FixedAsset, pk=pk)
    ctx = _shell(request, 'intake' if asset.status == FixedAsset.STATUS_WAREHOUSE else 'registry')
    if request.method == 'POST':
        blocked = _guard(request, 'asset_registry')
        if blocked:
            return blocked
        old_cost = asset.purchase_cost
        asset.name = request.POST.get('name') or asset.name
        asset.mxik = request.POST.get('mxik') or ''
        asset.description = request.POST.get('description') or ''
        asset.serial = request.POST.get('serial') or ''
        asset.department = request.POST.get('department') or asset.department
        asset.mol_name = request.POST.get('mol_name') or asset.mol_name
        asset.supplier = request.POST.get('supplier') or asset.supplier
        asset.doc_number = request.POST.get('doc_number') or asset.doc_number
        if request.POST.get('purchase_net'):
            asset.purchase_net = money(request.POST.get('purchase_net'))
        asset.save()
        refresh_cost(asset)
        if asset.in_operation and asset.depreciation_entries.filter(posted=True).exists() and asset.purchase_cost != old_cost:
            Posting.objects.create(
                asset=asset, kind='correction', event_date=timezone.localdate(),
                debit=asset.gl_account, credit='6010', amount=asset.purchase_cost - old_cost,
                note='Qiymat tuzatishi', correction=True,
            )
        messages.success(request, ctx['a']['saved'])
        return redirect('asset_card', pk=asset.pk)
    ctx.update({
        'asset': asset, 'life': life_months(asset.annual_rate), 'extras': asset.extra_costs.all(),
        'status_label': _status_label(asset, ctx['a']),
    })
    return render(request, 'assets/card.html', ctx)


@require_safe
def asset_intake(request):
    ctx = _shell(request, 'intake')
    qs = FixedAsset.objects.filter(status=FixedAsset.STATUS_WAREHOUSE)
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(inv_number__icontains=q) | Q(mxik__icontains=q))
    qs = _filter_assets(qs, request)
    rows = list(qs.select_related('warehouse'))
    if request.GET.get('export') == '1':
        return _xlsx('kirim.xlsx', workbook_bytes('Kirim', [
            'Inventar', 'MXIK', 'Nomi', 'Summa', 'Sana', 'Ombor', 'MOL',
        ], [[
            r.inv_number, r.mxik, r.name, r.purchase_cost, r.purchase_date,
            r.warehouse.name if r.warehouse else '', r.mol_name,
        ] for r in rows]))
    ctx.update({
        'rows': rows, 'q': q, 'total': sum((r.purchase_cost for r in rows), Decimal('0')),
        'warehouse_id': request.GET.get('warehouse') or '',
        'filters_open': _filters_open(request), 'get': request.GET,
        'accounts': sorted({a.gl_account for a in FixedAsset.objects.filter(status=FixedAsset.STATUS_WAREHOUSE).exclude(gl_account='')}),
    })
    return render(request, 'assets/intake.html', ctx)


def _save_intake(request, asset=None):
    asset = asset or FixedAsset(inv_number=request.POST.get('inv_number') or next_inv())
    asset.inv_number = request.POST.get('inv_number') or asset.inv_number
    asset.asset_type = request.POST.get('asset_type') or ASSET_TYPES[0]
    asset.name = request.POST.get('name') or asset.inv_number
    asset.mxik = request.POST.get('mxik') or ''
    asset.description = request.POST.get('description') or ''
    asset.serial = request.POST.get('serial') or ''
    asset.source = request.POST.get('source') or SOURCES[0]
    asset.doc_number = request.POST.get('doc_number') or ''
    asset.doc_date = _parse_date(request.POST.get('doc_date'))
    asset.supplier = request.POST.get('supplier') or ''
    asset.purchase_net = money(request.POST.get('purchase_net'))
    asset.vat_rate = money(request.POST.get('vat_rate') or 12)
    asset.vat_mode = request.POST.get('vat_mode') or FixedAsset.VAT_CREDIT
    asset.credit_percent = money(request.POST.get('credit_percent') or 100)
    asset.purchase_date = asset.doc_date or timezone.localdate()
    asset.mol_name = request.POST.get('mol_name') or ''
    wh_id = request.POST.get('warehouse')
    asset.warehouse = Warehouse.objects.filter(pk=wh_id).first() if wh_id else asset.warehouse
    gl, accum = accounts_for(asset.asset_type, warehouse=True)
    asset.gl_account = gl
    asset.accum_account = accum
    if request.FILES.get('attachment'):
        asset.attachment = request.FILES['attachment']
    asset.status = FixedAsset.STATUS_WAREHOUSE
    asset.save()
    refresh_cost(asset)
    return asset


@require_http_methods(['GET', 'POST'])
def asset_intake_new(request):
    ctx = _shell(request, 'intake')
    if request.method == 'POST':
        blocked = _guard(request, 'asset_intake')
        if blocked:
            return blocked
        inv = request.POST.get('inv_number') or next_inv()
        if FixedAsset.objects.filter(inv_number=inv).exists():
            messages.error(request, 'Inventar raqami band.')
            return redirect('asset_intake_new')
        asset = _save_intake(request)
        types = request.POST.getlist('extra_type')
        amounts = request.POST.getlist('extra_amount')
        vats = request.POST.getlist('extra_vat')
        credits = request.POST.getlist('extra_credit')
        docs = request.POST.getlist('extra_doc')
        for idx, extra_type in enumerate(types):
            if not extra_type:
                continue
            add_extra(
                asset, extra_type, amounts[idx] if idx < len(amounts) else 0,
                vats[idx] if idx < len(vats) else 0,
                (credits[idx] if idx < len(credits) else '1') == '1',
                docs[idx] if idx < len(docs) else '', _parse_date(request.POST.get('extra_date')),
            )
        action = request.POST.get('action')
        if action == 'commission':
            commission(
                asset, request.POST.get('department') or '', request.POST.get('mol_name') or '',
                _parse_date(request.POST.get('commissioned_on')) or timezone.localdate(),
                request.POST.get('annual_rate') or 0, request.POST.get('expense_account') or '9420',
            )
            messages.success(request, ctx['a']['confirmed'])
            return redirect('asset_registry')
        messages.success(request, ctx['a']['saved'])
        return redirect('asset_intake')
    ctx.update({'next_inv': next_inv(), 'asset': None})
    return render(request, 'assets/intake_form.html', ctx)


@require_POST
def asset_commission(request, pk):
    blocked = _guard(request, 'asset_intake')
    if blocked:
        return blocked
    asset = get_object_or_404(FixedAsset, pk=pk, status=FixedAsset.STATUS_WAREHOUSE)
    commission(
        asset,
        request.POST.get('department') or asset.department or 'Ma’muriyat',
        request.POST.get('mol_name') or asset.mol_name,
        _parse_date(request.POST.get('commissioned_on')) or timezone.localdate(),
        request.POST.get('annual_rate') or asset.annual_rate or 20,
        request.POST.get('expense_account') or '9420',
    )
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_intake')


@require_POST
def asset_commission_bulk(request):
    blocked = _guard(request, 'asset_intake')
    if blocked:
        return blocked
    ids = request.POST.getlist('ids')
    for asset in FixedAsset.objects.filter(pk__in=ids, status=FixedAsset.STATUS_WAREHOUSE):
        commission(
            asset,
            request.POST.get('department') or 'Ma’muriyat',
            request.POST.get('mol_name') or asset.mol_name or 'A. Karimov',
            _parse_date(request.POST.get('commissioned_on')) or timezone.localdate(),
            request.POST.get('annual_rate') or 20,
            request.POST.get('expense_account') or '9420',
        )
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_intake')


@require_safe
def asset_modern(request):
    ctx = _shell(request, 'modern')
    qs = FixedAsset.objects.filter(status__in=[
        FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED,
    ])
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(inv_number__icontains=q) | Q(mxik__icontains=q))
    qs = _filter_assets(qs, request)
    rows = []
    tot_res = tot_mod = tot_all = Decimal('0')
    for asset in qs.prefetch_related('modernizations'):
        base_residual = money(asset.residual - asset.modernization_total) if asset.modernization_total else asset.residual
        # List residual is the depreciated residual before adding modernization already in residual.
        # After modernization, residual already includes the added amount. Show residual minus modernization
        # only when that stays non-negative; otherwise show current residual.
        shown_residual = asset.residual - asset.modernization_total
        if shown_residual < 0:
            shown_residual = asset.residual
        history = [
            {
                'date': row.event_date.strftime('%d.%m.%Y') if row.event_date else '',
                'name': row.name, 'amount': str(row.amount), 'months': row.added_months,
                'act': row.act_number,
            }
            for row in asset.modernizations.all() if row.confirmed
        ]
        rows.append({
            'obj': asset, 'residual': shown_residual, 'total': shown_residual + asset.modernization_total,
            'history': history,
        })
        tot_res += shown_residual
        tot_mod += asset.modernization_total
        tot_all += shown_residual + asset.modernization_total
    if request.GET.get('export') == '1':
        return _xlsx('modern.xlsx', workbook_bytes('Modern', [
            'Inventar', 'Nomi', 'Qoldiq', 'Modernizatsiya', 'Jami',
        ], [[r['obj'].inv_number, r['obj'].name, r['residual'], r['obj'].modernization_total, r['total']] for r in rows]))
    ctx.update({
        'rows': rows, 'q': q, 'tot_res': tot_res, 'tot_mod': tot_mod, 'tot_all': tot_all,
        'filters_open': _filters_open(request), 'get': request.GET,
        'accounts': sorted({a.gl_account for a in FixedAsset.objects.exclude(gl_account='')}),
    })
    return render(request, 'assets/modern.html', ctx)


@require_POST
def asset_modern_save(request, pk):
    blocked = _guard(request, 'asset_modern')
    if blocked:
        return blocked
    asset = get_object_or_404(FixedAsset, pk=pk)
    if request.POST.get('draft') == '1':
        messages.success(request, _a(request)['saved'])
        return redirect('asset_modern')
    rows = []
    names = request.POST.getlist('mod_name')
    amounts = request.POST.getlist('mod_amount')
    dates = request.POST.getlist('mod_date')
    for idx, name in enumerate(names):
        rows.append({
            'name': name,
            'amount': amounts[idx] if idx < len(amounts) else 0,
            'date': _parse_date(dates[idx] if idx < len(dates) else ''),
        })
    confirm_modernization(
        asset, rows, request.POST.get('added_months') or 0,
        request.POST.get('act_number') or '', _parse_date(request.POST.get('act_date')),
    )
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_modern')


@require_safe
def asset_modern_history(request, pk):
    asset = get_object_or_404(FixedAsset, pk=pk)
    rows = asset.modernizations.filter(confirmed=True)
    return _xlsx('modern-tarix.xlsx', workbook_bytes('Tarix', [
        'Sana', 'Nomi', 'Summa', 'Muddat', 'Dalolatnoma',
    ], [[r.event_date, r.name, r.amount, r.added_months, r.act_number] for r in rows]))


@require_http_methods(['GET', 'POST'])
def asset_depreciation(request):
    if request.method == 'POST':
        blocked = _guard(request, 'asset_depreciation')
        if blocked:
            return blocked
        year, month, today = _period(request)
        if (year, month) > (today.year, today.month):
            messages.error(request, 'Prognoz oyini hisoblash mumkin emas.')
        else:
            post_month(year, month)
            messages.success(request, _a(request)['confirmed'])
        return redirect(f"{reverse('asset_depreciation')}?year={year}&month={month}")
    ctx = _shell(request, 'depr', with_months=True)
    year, month, today = ctx['av_year'], ctx['av_month'], ctx['today']
    qs = FixedAsset.objects.filter(status__in=[
        FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED,
    ])
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(inv_number__icontains=q))
    qs = _filter_assets(qs, request)
    rows = []
    totals = {'initial': Decimal('0'), 'monthly': Decimal('0'), 'accum': Decimal('0'), 'residual': Decimal('0')}
    active_count = 0
    for asset in qs.prefetch_related('conservation_events'):
        snap = preview_month(asset, year, month)
        events = [
            {
                'date': ev.event_date.strftime('%d.%m.%Y'),
                'action': 'Konservatsiyaga o‘tkazildi' if ev.action == 'start' else 'Konservatsiyadan qaytarildi',
                'order': ev.order_number, 'reason': ev.reason,
            }
            for ev in asset.conservation_events.all()
        ]
        rows.append({'obj': asset, **snap, 'status': _status_label(asset, ctx['a']), 'events': events})
        totals['initial'] += asset.gross_value
        totals['monthly'] += snap['monthly']
        totals['accum'] += snap['accumulated']
        totals['residual'] += snap['residual']
        if asset.status == FixedAsset.STATUS_ACTIVE:
            active_count += 1
    forecast = (year, month) > (today.year, today.month)
    if request.GET.get('export') == '1':
        return _xlsx('amort.xlsx', workbook_bytes('Amort', [
            'Inventar', 'Nomi', 'Oylik', 'Qoldiq',
        ], [[r['obj'].inv_number, r['obj'].name, r['monthly'], r['residual']] for r in rows]))
    ctx.update({
        'rows': rows, 'q': q, 'totals': totals, 'active_count': active_count,
        'forecast': forecast,
        'period_label': f"{MONTHS[_lang(request)][month - 1]} {year} - {ctx['a']['forecast'] if forecast else ctx['a']['current_calc']}",
        'tax_kpi': '—' if forecast else som(totals['monthly']),
        'filters_open': _filters_open(request), 'get': request.GET,
        'accounts': sorted({a.gl_account for a in FixedAsset.objects.exclude(gl_account='')}),
    })
    return render(request, 'assets/depreciation.html', ctx)


@require_POST
def asset_conserve(request, pk):
    blocked = _guard(request, 'asset_depreciation')
    if blocked:
        return blocked
    asset = get_object_or_404(FixedAsset, pk=pk)
    try:
        if request.POST.get('action') == 'return':
            return_conservation(
                asset, _parse_date(request.POST.get('event_date')) or timezone.localdate(),
                request.POST.get('order_number') or '', request.POST.get('reason') or '',
            )
        else:
            start_conservation(
                asset, _parse_date(request.POST.get('event_date')) or timezone.localdate(),
                request.POST.get('order_number') or '', request.POST.get('reason') or '',
            )
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, _a(request)['saved'])
    return redirect('asset_depreciation')


@require_safe
def asset_conserve_excel(request, pk):
    asset = get_object_or_404(FixedAsset, pk=pk)
    return _xlsx('konservatsiya.xlsx', workbook_bytes('Tarix', [
        'Sana', 'Amal', 'Buyruq', 'Sabab',
    ], [[
        e.event_date, 'Konservatsiyaga o‘tkazildi' if e.action == 'start' else 'Konservatsiyadan qaytarildi',
        e.order_number, e.reason,
    ] for e in asset.conservation_events.all()]))


@require_safe
def asset_disposal(request):
    ctx = _shell(request, 'disposal')
    qs = FixedAsset.objects.filter(status__in=[
        FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED,
    ])
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(inv_number__icontains=q))
    qs = _filter_assets(qs, request)
    rows = list(qs)
    if request.GET.get('export') == '1':
        return _xlsx('chiqim.xlsx', workbook_bytes('Chiqim', [
            'Inventar', 'Nomi', 'Boshlangich', 'Yigilgan', 'Qoldiq', 'Muddat',
        ], [[r.inv_number, r.name, r.gross_value, r.accumulated, r.residual, r.remaining_months] for r in rows]))
    active_n = sum(1 for r in rows if r.status != FixedAsset.STATUS_FINISHED)
    finished_n = sum(1 for r in rows if r.status == FixedAsset.STATUS_FINISHED)
    ctx.update({
        'rows': rows, 'q': q, 'active_n': active_n, 'finished_n': finished_n,
        'filters_open': _filters_open(request), 'get': request.GET,
        'accounts': sorted({a.gl_account for a in FixedAsset.objects.exclude(gl_account='')}),
    })
    return render(request, 'assets/disposal.html', ctx)


@require_POST
def asset_dispose(request, pk):
    blocked = _guard(request, 'asset_disposal')
    if blocked:
        return blocked
    asset = get_object_or_404(FixedAsset, pk=pk)
    dispose(asset, {
        'disposal_type': request.POST.get('disposal_type'),
        'event_date': _parse_date(request.POST.get('event_date')) or timezone.localdate(),
        'reason': request.POST.get('reason'),
        'act_number': request.POST.get('act_number'),
        'act_date': _parse_date(request.POST.get('act_date')),
        'assessed_value': request.POST.get('assessed_value'),
        'to_department': request.POST.get('to_department'),
        'from_person': request.POST.get('from_person'),
        'to_person': request.POST.get('to_person'),
    })
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_disposal')


@require_safe
def asset_leases(request):
    ctx = _shell(request, 'lease')
    qs = LeaseContract.objects.all()
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(lessor_name__icontains=q))
    if request.GET.get('status'):
        qs = qs.filter(status=request.GET['status'])
    if request.GET.get('property_type'):
        ptype = request.GET['property_type']
        if ptype == 'Bino':
            qs = qs.filter(Q(property_type='Bino') | Q(property_type__startswith='Bino'))
        else:
            qs = qs.filter(property_type=ptype)
    rows = list(qs)
    if request.GET.get('export') == '1':
        return _xlsx('ijara.xlsx', workbook_bytes('Ijara', [
            'Raqam', 'Beruvchi', 'Summa', 'Soliq', 'Holati',
        ], [[r.number, r.lessor_name, r.monthly_amount, r.tax_amount, r.status] for r in rows]))
    ctx.update({
        'rows': rows, 'q': q,
        'total_rent': sum((r.monthly_amount for r in rows), Decimal('0')),
        'total_jshds': sum((r.tax_amount for r in rows if r.tax_kind == 'jshds'), Decimal('0')),
        'total_vat': sum((r.tax_amount for r in rows if r.tax_kind == 'vat'), Decimal('0')),
        'filters_open': _filters_open(request) or bool(request.GET.get('property_type')),
        'get': request.GET,
    })
    return render(request, 'assets/leases.html', ctx)


def _lease_from_post(request, lease=None):
    lease = lease or LeaseContract(number=request.POST.get('number') or _next_lease())
    lease.number = request.POST.get('number') or lease.number
    lease.contract_date = _parse_date(request.POST.get('contract_date')) or timezone.localdate()
    lease.start_date = _parse_date(request.POST.get('start_date')) or lease.contract_date
    lease.indefinite = request.POST.get('indefinite') == '1'
    lease.end_date = None if lease.indefinite else _parse_date(request.POST.get('end_date'))
    lease.lease_type = request.POST.get('lease_type') or 'Operativ ijara (001)'
    lease.e_status = request.POST.get('e_status') or ''
    lease.e_id = request.POST.get('e_id') or ''
    lease.lessor_type = request.POST.get('lessor_type') or 'company'
    lease.lessor_name = request.POST.get('lessor_name') or ''
    lease.tax_id = request.POST.get('tax_id') or ''
    lease.account = request.POST.get('account') or ''
    lease.mfo = request.POST.get('mfo') or ''
    lease.certificate = request.POST.get('certificate') or ''
    lease.vat_payer = request.POST.get('vat_payer') == '1'
    lease.property_type = request.POST.get('property_type') or 'Uskuna'
    lease.mxik = request.POST.get('mxik') or ''
    lease.property_name = request.POST.get('property_name') or ''
    lease.department = request.POST.get('department') or ''
    lease.mol_name = request.POST.get('mol_name') or ''
    lease.free_use = request.POST.get('free_use') == '1'
    lease.vat_included = request.POST.get('vat_included') == '1'
    lease.calc_mode = request.POST.get('calc_mode') or 'brutto'
    lease.period = request.POST.get('period') or 'Oylik'
    lease.monthly_amount = money(request.POST.get('monthly_amount'))
    lease.property_data = {k: request.POST.get(k) or '' for k in (
        'crew', 'model', 'year', 'plate', 'color', 'body', 'engine', 'contract_value', 'fuel',
        'registered_by', 'insurance', 'lessee', 'cadastre', 'region', 'address', 'area1', 'area2',
        'usage', 'serial', 'qty',
    )}
    totals = lease_totals(
        lease.lessor_type, lease.vat_payer, lease.free_use, lease.monthly_amount,
        lease.vat_included, lease.calc_mode,
    )
    lease.tax_kind = totals['tax_kind']
    lease.tax_amount = totals['tax']
    lease.payable = totals['payable']
    if lease.free_use:
        lease.monthly_amount = Decimal('0')
    if request.FILES.get('attachment'):
        lease.attachment = request.FILES['attachment']
    lease.status = LeaseContract.STATUS_ACTIVE
    lease.save()
    return lease


def _next_lease():
    n = LeaseContract.objects.count() + 1
    while LeaseContract.objects.filter(number=f'LI-{n:03d}').exists():
        n += 1
    return f'LI-{n:03d}'


@require_http_methods(['GET', 'POST'])
def asset_lease_form(request, pk=None):
    lease = get_object_or_404(LeaseContract, pk=pk) if pk else None
    ctx = _shell(request, 'lease')
    if request.method == 'POST':
        blocked = _guard(request, 'asset_leases')
        if blocked:
            return blocked
        if lease and lease.status == LeaseContract.STATUS_CLOSED and request.POST.get('action') != 'reopen':
            messages.error(request, 'Yakunlangan shartnoma o‘zgartirilmaydi.')
            return redirect('asset_lease_edit', pk=lease.pk)
        saved = _lease_from_post(request, lease)
        messages.success(request, ctx['a']['confirmed'])
        return redirect('asset_lease_edit', pk=saved.pk)
    pdata = (lease.property_data or {}) if lease else {}
    ptype = lease.property_type if lease else 'Uskuna'
    if ptype == 'Bino':
        ptype = 'Bino / Ko‘chmas mulk'
    ctx.update({
        'lease': lease, 'next_number': lease.number if lease else _next_lease(),
        'readonly': bool(lease and lease.status == LeaseContract.STATUS_CLOSED),
        'pdata': pdata, 'ptype': ptype,
    })
    return render(request, 'assets/lease_form.html', ctx)


@require_safe
def asset_inventory(request):
    ctx = _shell(request, 'inventory')
    qs = AssetCount.objects.all()
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(lines__name__icontains=q) | Q(lines__mxik__icontains=q) | Q(lines__inv_number__icontains=q)).distinct()
    if request.GET.get('status'):
        qs = qs.filter(status=request.GET['status'])
    rows = list(qs.order_by('counted_at', 'id'))
    if request.GET.get('export') == '1':
        return _xlsx('inventar.xlsx', workbook_bytes('Inventar', [
            'Sana', 'Raqam', 'Bolim', 'Farq', 'Holati',
        ], [[timezone.localtime(r.counted_at).replace(tzinfo=None), r.number, r.departments, r.difference, r.status] for r in rows]))
    ctx.update({'rows': rows, 'q': q, 'filters_open': _filters_open(request), 'get': request.GET})
    return render(request, 'assets/inventory.html', ctx)


@require_POST
def asset_inventory_bulk(request):
    blocked = _guard(request, 'asset_inventory')
    if blocked:
        return blocked
    action = request.POST.get('bulk_action')
    ids = request.POST.getlist('ids')
    status = AssetCount.STATUS_CONFIRMED if action == 'confirm' else AssetCount.STATUS_CANCELLED
    AssetCount.objects.filter(pk__in=ids, status=AssetCount.STATUS_OPEN).update(status=status)
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_inventory')


@require_POST
def asset_inventory_confirm(request, pk):
    blocked = _guard(request, 'asset_inventory')
    if blocked:
        return blocked
    count = get_object_or_404(AssetCount, pk=pk, status=AssetCount.STATUS_OPEN)
    count.status = AssetCount.STATUS_CONFIRMED
    count.save(update_fields=['status'])
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_inventory')


def _recount(count):
    book = actual = Decimal('0')
    reasons = []
    for line in count.lines.all():
        line.difference = money(line.actual_amount) - money(line.book_amount)
        line.save(update_fields=['difference'])
        book += line.book_amount
        actual += line.actual_amount
        if line.difference and line.reason and line.reason not in reasons:
            reasons.append(line.reason)
    count.book_total = book
    count.actual_total = actual
    count.difference = actual - book
    if reasons:
        count.reason = ', '.join(reasons)[:255]
    if count.difference < 0 and not count.guilty:
        count.guilty = 'Aniqlanmagan'
    count.save()


@require_http_methods(['GET', 'POST'])
def asset_inventory_form(request, pk=None):
    count = get_object_or_404(AssetCount, pk=pk) if pk else None
    ctx = _shell(request, 'inventory')
    readonly = bool(count and count.status != AssetCount.STATUS_OPEN)
    if request.method == 'POST':
        blocked = _guard(request, 'asset_inventory')
        if blocked:
            return blocked
        if readonly:
            messages.error(request, 'Tasdiqlangan inventarizatsiya o‘zgartirilmaydi.')
            return redirect('asset_inventory_edit', pk=count.pk)
        if count is None:
            count = AssetCount(number=_next_count(), counted_at=timezone.now(), status=AssetCount.STATUS_OPEN)
        count.order_ref = request.POST.get('order_ref') or ''
        count.chair = request.POST.get('chair') or ''
        count.members = ', '.join(request.POST.getlist('members'))
        count.method = request.POST.get('method') or 'Oddiy inventarizatsiya'
        count.departments = ', '.join(request.POST.getlist('departments'))
        count.mol_names = ', '.join(request.POST.getlist('mol_names'))
        count.blind = request.POST.get('blind') == '1'
        raw_when = request.POST.get('counted_at')
        if raw_when:
            try:
                count.counted_at = timezone.make_aware(datetime.fromisoformat(raw_when))
            except ValueError:
                pass
        if request.FILES.get('attachment'):
            count.attachment = request.FILES['attachment']
        count.save()
        if request.POST.get('load_assets') == '1':
            depts = [d.strip() for d in count.departments.split(',') if d.strip()]
            assets = FixedAsset.objects.filter(status__in=[FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED])
            if depts:
                assets = assets.filter(department__in=depts)
            for asset in assets:
                AssetCountLine.objects.get_or_create(count=count, inv_number=asset.inv_number, defaults={
                    'name': asset.name, 'mxik': asset.mxik, 'department': asset.department,
                    'book_qty': 1, 'book_amount': asset.residual, 'actual_qty': 1, 'actual_amount': asset.residual,
                    'responsible': asset.mol_name,
                })
        if request.POST.get('add_line') == '1':
            AssetCountLine.objects.create(count=count, inv_number=request.POST.get('line_inv') or 'AV-NEW', name=request.POST.get('line_name') or 'Yangi', book_qty=0, book_amount=0, actual_qty=1)
        ids = request.POST.getlist('line_id')
        if request.POST.get('delete_line'):
            ids = [request.POST['delete_line']]
        if request.POST.get('delete_lines') == '1' or request.POST.get('delete_line'):
            count.lines.filter(pk__in=ids).delete()
        for line in count.lines.all():
            prefix = f'line_{line.pk}_'
            if prefix + 'actual_qty' in request.POST:
                line.actual_qty = money(request.POST.get(prefix + 'actual_qty'))
                line.actual_amount = money(request.POST.get(prefix + 'actual_amount'))
                line.reason = request.POST.get(prefix + 'reason') or ''
                line.condition = request.POST.get(prefix + 'condition') or line.condition
                line.responsible = request.POST.get(prefix + 'responsible') or line.responsible
                line.save()
        _recount(count)
        if request.FILES.get('import_file'):
            _import_count(count, request.FILES['import_file'])
            _recount(count)
        if request.POST.get('action') == 'confirm':
            count.status = AssetCount.STATUS_CONFIRMED
            count.save(update_fields=['status'])
            messages.success(request, ctx['a']['confirmed'])
            return redirect('asset_inventory')
        messages.success(request, ctx['a']['saved'])
        return redirect('asset_inventory_edit', pk=count.pk)
    ctx.update({
        'count': count,
        'readonly': readonly,
        'next_number': count.number if count else _next_count(),
        'lines': count.lines.all() if count else [],
        'hide_book': bool(count and count.blind and count.status == AssetCount.STATUS_OPEN),
        'counted_value': timezone.localtime(count.counted_at if count else timezone.now()).strftime('%Y-%m-%dT%H:%M'),
    })
    return render(request, 'assets/inventory_form.html', ctx)


def _next_count():
    year = timezone.localdate().year
    n = AssetCount.objects.filter(number__endswith=f'/{year}').count() + 1
    while AssetCount.objects.filter(number=f'AV-INV-{n:03d}/{year}').exists():
        n += 1
    return f'AV-INV-{n:03d}/{year}'


def _import_count(count, uploaded):
    from openpyxl import load_workbook
    wb = load_workbook(uploaded, data_only=True)
    for raw in list(wb.active.iter_rows(values_only=True))[1:]:
        if not raw or not raw[0]:
            continue
        AssetCountLine.objects.update_or_create(
            count=count, inv_number=str(raw[0]),
            defaults={
                'name': str(raw[1] or raw[0]),
                'mxik': str(raw[2] or ''),
                'department': str(raw[3] or ''),
                'actual_qty': money(raw[4] if len(raw) > 4 else 0),
                'actual_amount': money(raw[5] if len(raw) > 5 else 0),
                'condition': str(raw[6] or 'Yaxshi') if len(raw) > 6 else 'Yaxshi',
            },
        )


@require_safe
def asset_inventory_template(request):
    return _xlsx('inventar-shablon.xlsx', count_template())


@require_safe
def asset_archive(request):
    ctx = _shell(request, 'archive')
    rows = FixedAsset.objects.filter(status=FixedAsset.STATUS_ARCHIVED).select_related('warehouse')
    if request.GET.get('export') == '1':
        return _xlsx('arxiv.xlsx', workbook_bytes('Arxiv', [
            'Inventar', 'Nomi', 'MXIK', 'Qoldiq', 'Dalolatnoma',
        ], [[r.inv_number, r.name, r.mxik, r.residual, r.archive_act] for r in rows]))
    ctx['rows'] = rows
    return render(request, 'assets/archive.html', ctx)


def _exit(asset, kind):
    doc, _ = ArchiveExit.objects.get_or_create(asset=asset, kind=kind)
    return doc


@require_http_methods(['GET', 'POST'])
def asset_archive_form(request, pk, kind):
    asset = get_object_or_404(FixedAsset, pk=pk)
    doc = _exit(asset, kind)
    ctx = _shell(request, 'archive')
    if request.method == 'POST':
        blocked = _guard(request, 'asset_archive')
        if blocked:
            return blocked
        if doc.status == ArchiveExit.STATUS_CONFIRMED:
            return redirect('asset_archive_form', pk=pk, kind=kind)
        payload = {k: request.POST.get(k) or '' for k in request.POST.keys() if k != 'csrfmiddlewaretoken'}
        doc.payload = payload
        price = money(request.POST.get('price') or request.POST.get('market') or 0)
        rate = money(request.POST.get('vat_rate') or 12)
        if kind == ArchiveExit.KIND_SALE:
            vat, total, profit = sale_figures(price, rate, asset.residual)
            doc.amount = total
            doc.profit = profit
            payload['vat'] = str(vat)
            payload['total'] = str(total)
        elif kind == ArchiveExit.KIND_FREE:
            vat, total = free_figures(price or asset.residual, rate)
            doc.amount = total
            payload['vat'] = str(vat)
            payload['total'] = str(total)
        elif kind == ArchiveExit.KIND_RETURN:
            doc.lines.all().delete()
            names = request.POST.getlist('line_name')
            total = Decimal('0')
            for idx, name in enumerate(names):
                if not name:
                    continue
                qty = money(request.POST.getlist('line_qty')[idx] if idx < len(request.POST.getlist('line_qty')) else 1)
                line_price = money(request.POST.getlist('line_price')[idx] if idx < len(request.POST.getlist('line_price')) else 0)
                ArchiveLine.objects.create(exit=doc, name=name, unit=request.POST.getlist('line_unit')[idx] if idx < len(request.POST.getlist('line_unit')) else 'dona', qty=qty, price=line_price, total=money(qty * line_price))
                total += money(qty * line_price)
            doc.amount = total
        elif kind == ArchiveExit.KIND_UTIL:
            doc.lines.all().delete()
            names = request.POST.getlist('line_name')
            total = Decimal('0')
            for idx, name in enumerate(names):
                if not name:
                    continue
                qty = money(request.POST.getlist('line_qty')[idx] if idx < len(request.POST.getlist('line_qty')) else 0)
                line_price = money(request.POST.getlist('line_price')[idx] if idx < len(request.POST.getlist('line_price')) else 0)
                ArchiveLine.objects.create(
                    exit=doc, name=name,
                    unit=request.POST.getlist('line_unit')[idx] if idx < len(request.POST.getlist('line_unit')) else 'dona',
                    qty=qty, price=line_price, total=money(qty * line_price),
                )
                total += money(qty * line_price)
            payload['scrap_total'] = str(total)
            payload['scrap'] = request.POST.get('scrap') == '1'
            wh = Warehouse.objects.filter(name=request.POST.get('scrap_warehouse')).first()
            if wh:
                payload['warehouse_id'] = wh.pk
            doc.amount = money(request.POST.get('service_cost'))
        doc.payload = payload
        if request.POST.get('doc_action') == 'contract':
            doc.contract_state = 'Yaratilgan'
        if request.POST.get('doc_action') == 'ehf':
            doc.ehf_state = 'Yaratilgan'
        if request.POST.get('doc_action') == 'poa':
            doc.poa_state = 'Yaratilgan'
        doc.save()
        if request.POST.get('action') == 'confirm':
            confirm_archive(doc)
            messages.success(request, ctx['a']['confirmed'])
            return redirect('asset_archive_form', pk=pk, kind=kind)
        messages.success(request, ctx['a']['saved'])
        return redirect('asset_archive_form', pk=pk, kind=kind)
    payload = doc.payload or {}
    price = money(payload.get('price') or payload.get('market') or (asset.residual if kind != ArchiveExit.KIND_SALE else 0))
    vat, total, profit = sale_figures(payload.get('price') or 0, payload.get('vat_rate') or 12, asset.residual)
    free_vat, free_total = free_figures(payload.get('market') or asset.residual, payload.get('vat_rate') or 12)
    ctx.update({
        'asset': asset, 'doc': doc, 'kind': kind, 'payload': payload,
        'sale_vat': vat, 'sale_total': total, 'sale_profit': profit,
        'free_vat': free_vat, 'free_total': free_total,
        'lines': doc.lines.all(),
        'line_total': sum((ln.total for ln in doc.lines.all()), Decimal('0')),
        'products': Nomenclature.objects.filter(active=True)[:40],
    })
    return render(request, 'assets/archive_form.html', ctx)


@require_POST
def asset_archive_post(request, pk, kind):
    blocked = _guard(request, 'asset_archive')
    if blocked:
        return blocked
    doc = get_object_or_404(ArchiveExit, asset_id=pk, kind=kind, status=ArchiveExit.STATUS_CONFIRMED)
    doc.posted = True
    doc.save(update_fields=['posted', 'updated_at'])
    Posting.objects.create(
        asset=doc.asset, kind='gl', event_date=timezone.localdate(),
        amount=doc.amount, note='Buxgalteriya provodkasi',
    )
    messages.success(request, _a(request)['confirmed'])
    return redirect('asset_postings')


@require_safe
def asset_postings(request):
    ctx = _shell(request, 'archive')
    ctx['rows'] = Posting.objects.select_related('asset')[:200]
    return render(request, 'assets/postings.html', ctx)


@require_safe
def asset_archive_pdf(request, pk, kind):
    asset = get_object_or_404(FixedAsset, pk=pk)
    doc = _exit(asset, kind)
    content = act_pdf(f'{kind} {asset.inv_number}', [
        asset.name, asset.mxik, f'Qoldiq: {som(asset.residual)}',
        f'Holat: {doc.status}', f'Summa: {som(doc.amount)}',
    ])
    return _pdf(f'{asset.inv_number}-{kind}.pdf', content)


@require_safe
def asset_depreciation_redirect(request):
    return redirect('asset_depreciation')


@require_safe
def asset_inventory_redirect(request):
    return redirect('asset_inventory')
