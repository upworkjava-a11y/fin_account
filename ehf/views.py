"""EHF screens. Didox is not called; DIDOX_API_BASE stays empty and every send is local."""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from core.i18n_labels import resolve_lang

from .excel_io import CARDS, build_template, card_by_key, guide_text, import_workbook
from .labels import labels_for
from .models import Counterparty, Document, DocumentLine, ExcelUpload, LedgerEntry, SavedCard
from .pdfs import documents_download, payment_order_pdf
from .seed import ensure_seed, org_profile

INCOMING_TABS = [
    ('all', 'st_all'),
    (Document.ST_WAIT_SELF, 'st_wait_self'),
    (Document.ST_SIGNED, 'st_signed'),
    (Document.ST_REJECTED, 'st_rejected'),
    (Document.ST_CANCELLED, 'st_cancelled'),
    ('trusted', 'st_trusted'),
]
OUTGOING_TABS = [
    ('all', 'st_all'),
    (Document.ST_WAIT_PARTNER, 'st_wait_partner'),
    (Document.ST_WAIT_AGENT, 'st_wait_agent'),
    (Document.ST_SIGNED, 'st_signed'),
    (Document.ST_REJECTED, 'st_rejected'),
    (Document.ST_CANCELLED, 'st_cancelled'),
]
DRAFT_TABS = [
    ('all', 'st_all'),
    (Document.ST_DRAFT, 'st_created'),
    (Document.ST_CANCELLED, 'st_cancelled'),
]
KINDS = [
    Document.KIND_INVOICE, Document.KIND_ACT, Document.KIND_POWER,
    Document.KIND_TTN, Document.KIND_HYBRID, Document.KIND_FREE,
]
FLAG_FIELDS = ('factoring', 'unilateral', 'intermediary', 'vat_exempt', 'marked', 'unpaid')
SORTS = {
    'updated': 'updated_at',
    'number': 'number',
    'contract': 'contract_number',
}


def _e(request):
    return labels_for(resolve_lang(request))


def _parse_date(value):
    value = (value or '').strip()
    if not value:
        return None
    for fmt in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _decimal(value, default='0'):
    text = (value or '').strip().replace(' ', '').replace(',', '.')
    if not text:
        return Decimal(default)
    try:
        return Decimal(text)
    except InvalidOperation:
        return Decimal(default)


def _checked(request, name, default=False):
    if 'filtered' not in request.GET and name not in request.GET:
        return default
    return request.GET.get(name) == '1'


def _base_queryset(mode):
    if mode == 'in':
        return Document.objects.filter(direction=Document.DIR_IN, is_draft=False)
    if mode == 'out':
        return Document.objects.filter(direction=Document.DIR_OUT, is_draft=False)
    return Document.objects.filter(is_draft=True)


def _apply_filters(qs, request, include_status=True, mode='in'):
    g = request.GET
    if g.get('kind') in KINDS:
        qs = qs.filter(kind=g['kind'])
    if g.get('number'):
        qs = qs.filter(number__icontains=g['number'].strip())
    if g.get('amount'):
        qs = qs.filter(amount_with_vat=_decimal(g['amount']))
    doc_from, doc_to = _parse_date(g.get('doc_from')), _parse_date(g.get('doc_to'))
    if doc_from:
        qs = qs.filter(doc_date__gte=doc_from)
    if doc_to:
        qs = qs.filter(doc_date__lte=doc_to)
    if g.get('contract'):
        qs = qs.filter(contract_number__icontains=g['contract'].strip())
    contract_date = _parse_date(g.get('contract_date'))
    if contract_date:
        qs = qs.filter(contract_date=contract_date)
    created_on = _checked(request, 'by_created', default=True)
    updated_on = _checked(request, 'by_updated', default=False)
    start, end = _parse_date(g.get('date_from')), _parse_date(g.get('date_to'))
    if (start or end) and (created_on or updated_on):
        ranged = Q()
        if created_on:
            part = Q()
            if start:
                part &= Q(created_at__date__gte=start)
            if end:
                part &= Q(created_at__date__lte=end)
            ranged |= part
        if updated_on:
            part = Q()
            if start:
                part &= Q(updated_at__date__gte=start)
            if end:
                part &= Q(updated_at__date__lte=end)
            ranged |= part
        qs = qs.filter(ranged)
    for flag in FLAG_FIELDS:
        if g.get(flag) == '1':
            qs = qs.filter(**{flag: True})
    query = (g.get('q') or '').strip()
    if query:
        qs = qs.filter(Q(counterparty_name__icontains=query) | Q(stir__icontains=query))
    if include_status:
        tab = g.get('tab') or 'all'
        if mode == 'in' and tab == 'trusted':
            qs = qs.filter(trusted=True)
        elif tab not in ('', 'all', 'trusted'):
            qs = qs.filter(status=tab)
    return qs


def _order(qs, request):
    key = request.GET.get('sort') or 'updated'
    field = SORTS.get(key, 'updated_at')
    desc = (request.GET.get('order') or 'desc') != 'asc'
    if key == 'updated' and 'order' not in request.GET:
        desc = True
    prefix = '-' if desc else ''
    return qs.order_by(prefix + field, prefix + 'id')


def _qs(request, **overrides):
    data = request.GET.copy()
    for key, value in overrides.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    return data.urlencode()


def _tabs(request, mode):
    spec = {'in': INCOMING_TABS, 'out': OUTGOING_TABS, 'draft': DRAFT_TABS}[mode]
    base = _apply_filters(_base_queryset(mode), request, include_status=False, mode=mode)
    e = _e(request)
    current = request.GET.get('tab') or 'all'
    tabs = []
    for key, label_key in spec:
        if key == 'trusted':
            count = base.filter(trusted=True).count()
        elif key == 'all':
            count = base.count()
        else:
            count = base.filter(status=key).count()
        tabs.append({
            'key': key,
            'label': e[label_key],
            'count': count,
            'active': current == key,
            'href': '?' + _qs(request, tab=key, page=None),
        })
    return tabs


def _list(request, mode):
    ensure_seed()
    e = _e(request)
    qs = _order(_apply_filters(_base_queryset(mode), request, mode=mode), request)
    try:
        per_page = int(request.GET.get('per') or 10)
    except ValueError:
        per_page = 10
    if per_page not in (10, 20, 50):
        per_page = 10
    paginator = Paginator(qs, per_page)
    page = paginator.get_page(request.GET.get('page') or 1)
    sorts = {}
    for key in SORTS:
        current = request.GET.get('sort') == key
        nxt = 'asc' if current and request.GET.get('order') != 'asc' else 'desc'
        if key == 'updated' and not current:
            nxt = 'asc'
        sorts[key] = '?' + _qs(request, sort=key, order=nxt, page=None)
    return render(request, 'ehf/list.html', {
        'e': e,
        'mode': mode,
        'org': org_profile(),
        'tabs': _tabs(request, mode),
        'page': page,
        'kinds': [(k, e['kind_' + k]) for k in KINDS],
        'filters': request.GET,
        'by_created': _checked(request, 'by_created', True),
        'by_updated': _checked(request, 'by_updated', False),
        'sorts': sorts,
        'sort': request.GET.get('sort') or 'updated',
        'order': request.GET.get('order') or 'desc',
        'per_page': per_page,
        'per_links': [
            (n, '?' + _qs(request, per=n, page=None)) for n in (10, 20, 50)
        ],
        'page_links': [
            (n, '?' + _qs(request, page=n)) for n in paginator.page_range
        ],
        'clear_url': request.path,
    })


@require_http_methods(['GET', 'POST'])
def incoming(request):
    if request.method == 'POST':
        return _download(request, 'in')
    return _list(request, 'in')


@require_http_methods(['GET', 'POST'])
def outgoing(request):
    if request.method == 'POST':
        return _download(request, 'out')
    return _list(request, 'out')


@require_http_methods(['GET', 'POST'])
def drafts(request):
    if request.method == 'POST':
        return _download(request, 'draft')
    return _list(request, 'draft')


def _download(request, mode):
    ids = request.POST.getlist('selected')
    docs = list(_base_queryset(mode).filter(pk__in=ids))
    if not docs:
        messages.error(request, _e(request)['empty'])
        return redirect(request.get_full_path() or request.path)
    payload, filename, content_type = documents_download(docs)
    response = HttpResponse(payload, content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@require_safe
def templates_page(request):
    ensure_seed()
    return render(request, 'ehf/templates_page.html', {'e': _e(request), 'org': org_profile()})


@require_http_methods(['GET', 'POST'])
def excel_page(request):
    ensure_seed()
    e = _e(request)
    tab = request.GET.get('tab') or 'upload'
    if request.method == 'POST':
        card = card_by_key(request.POST.get('card'))
        upload = request.FILES.get('file')
        if not card or upload is None:
            messages.error(request, e['excel_bad'])
        else:
            try:
                result = import_workbook(upload, card)
            except ValueError:
                messages.error(request, e['excel_bad'])
            else:
                messages.success(
                    request,
                    f"{e['excel_made']}: {result.created_count}. {e['excel_skipped']}: {result.skipped_count}.",
                )
                if result.message:
                    messages.warning(request, result.message)
        return redirect(reverse('ehf_excel') + '?tab=history')
    return render(request, 'ehf/excel.html', {
        'e': e,
        'org': org_profile(),
        'cards': CARDS,
        'tab': 'history' if tab == 'history' else 'upload',
        'history': ExcelUpload.objects.all(),
    })


@require_safe
def excel_template(request, key):
    card = card_by_key(key)
    if not card:
        raise Http404
    payload = build_template(card)
    response = HttpResponse(
        payload,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="ehf-{key}.xlsx"'
    return response


@require_safe
def excel_guide(request, key):
    card = card_by_key(key)
    if not card:
        raise Http404
    response = HttpResponse(guide_text(card), content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="ehf-{key}-yoriqnoma.txt"'
    return response


@require_safe
def excel_file(request, pk):
    upload = get_object_or_404(ExcelUpload, pk=pk)
    if not upload.file:
        raise Http404
    return FileResponse(upload.file.open('rb'), as_attachment=True, filename=upload.original_name or 'upload.xlsx')


def _seller_defaults():
    org = org_profile()
    return {
        'seller_name': org['name'],
        'seller_stir': org['stir'],
        'seller_address': org['address'],
        'seller_bank': org['bank'],
        'seller_mfo': org['mfo'],
        'seller_account': org['account'],
    }


def _apply_post(doc, request):
    p = request.POST
    doc.kind = p.get('kind') if p.get('kind') in KINDS else Document.KIND_INVOICE
    doc.number = (p.get('number') or '')[:64]
    doc.doc_date = _parse_date(p.get('doc_date'))
    doc.contract_number = (p.get('contract_number') or '')[:64]
    doc.contract_date = _parse_date(p.get('contract_date'))
    doc.counterparty_name = (p.get('buyer_name') or '')[:255]
    doc.stir = (p.get('buyer_stir') or '')[:14]
    doc.phone = (p.get('buyer_phone') or '')[:32]
    doc.buyer_address = (p.get('buyer_address') or '')[:255]
    doc.buyer_bank = (p.get('buyer_bank') or '')[:255]
    doc.buyer_mfo = (p.get('buyer_mfo') or '')[:16]
    doc.buyer_account = (p.get('buyer_account') or '')[:32]
    limits = {
        'seller_name': 255, 'seller_stir': 14, 'seller_address': 255,
        'seller_bank': 255, 'seller_mfo': 16, 'seller_account': 32,
    }
    for field, limit in limits.items():
        setattr(doc, field, (p.get(field) or '')[:limit])
    for flag in FLAG_FIELDS:
        setattr(doc, flag, p.get(flag) == '1')
    doc.transport_note = p.get('transport_note') or ''
    doc.note = p.get('note') or ''
    if request.FILES.get('attachment'):
        doc.attachment = request.FILES['attachment']
    if doc.stir:
        party, _ = Counterparty.objects.get_or_create(
            stir=doc.stir,
            defaults={'name': doc.counterparty_name or doc.stir, 'phone': doc.phone},
        )
        party.name = doc.counterparty_name or party.name
        party.phone = doc.phone
        party.address = doc.buyer_address
        party.bank_name = doc.buyer_bank
        party.mfo = doc.buyer_mfo
        party.account = doc.buyer_account
        party.save()
        doc.counterparty = party
    doc.save()
    doc.lines.all().delete()
    names = p.getlist('line_name')
    units = p.getlist('line_unit')
    qtys = p.getlist('line_qty')
    prices = p.getlist('line_price')
    rates = p.getlist('line_rate')
    position = 1
    for i, name in enumerate(names):
        if not (name or '').strip() and not (qtys[i] if i < len(qtys) else '') and not (prices[i] if i < len(prices) else ''):
            continue
        DocumentLine.objects.create(
            document=doc,
            position=position,
            name=(name or '')[:255],
            unit=(units[i] if i < len(units) else '')[:32],
            qty=_decimal(qtys[i] if i < len(qtys) else '0'),
            price=_decimal(prices[i] if i < len(prices) else '0'),
            vat_rate=_decimal(rates[i] if i < len(rates) else '12', '12'),
        )
        position += 1
    doc.recalculate()
    doc.save()
    return doc


def _form_context(request, doc):
    e = _e(request)
    lines = list(doc.lines.all()) if doc.pk else []
    if not lines:
        lines = [DocumentLine(position=1, vat_rate=Decimal('12'))]
    return {
        'e': e,
        'org': org_profile(),
        'doc': doc,
        'lines': lines,
        'kinds': [(k, e['kind_' + k]) for k in KINDS],
        'didox': bool(getattr(settings, 'DIDOX_API_BASE', '')),
    }


@require_http_methods(['GET', 'POST'])
def create(request):
    ensure_seed()
    if request.GET.get('fill_stir') and request.method == 'GET':
        party = Counterparty.objects.filter(stir=request.GET['fill_stir'].strip()).first()
        doc = Document(direction=Document.DIR_OUT, is_draft=True, status=Document.ST_DRAFT, **_seller_defaults())
        if party:
            doc.counterparty_name = party.name
            doc.stir = party.stir
            doc.phone = party.phone
            doc.buyer_address = party.address
            doc.buyer_bank = party.bank_name
            doc.buyer_mfo = party.mfo
            doc.buyer_account = party.account
        return render(request, 'ehf/form.html', _form_context(request, doc))
    doc = Document(direction=Document.DIR_OUT, is_draft=True, status=Document.ST_DRAFT, risk=Document.RISK_UNKNOWN, **_seller_defaults())
    if request.method == 'POST':
        return _save_form(request, doc, new=True)
    return render(request, 'ehf/form.html', _form_context(request, doc))


@require_http_methods(['GET', 'POST'])
def edit(request, pk):
    ensure_seed()
    doc = get_object_or_404(Document, pk=pk, is_draft=True)
    if request.method == 'POST':
        return _save_form(request, doc, new=False)
    return render(request, 'ehf/form.html', _form_context(request, doc))


def _save_form(request, doc, new):
    e = _e(request)
    action = request.POST.get('action') or 'save'
    if action == 'cancel':
        return redirect('ehf_drafts')
    if action == 'delete' and doc.pk:
        doc.status = Document.ST_CANCELLED
        doc.is_draft = True
        doc.save(update_fields=['status', 'is_draft', 'updated_at'])
        return redirect('ehf_drafts')
    _apply_post(doc, request)
    if action == 'send':
        ready = doc.number and doc.counterparty_name and doc.stir and doc.lines.exists()
        if not ready:
            messages.error(request, e['send_need'])
            return render(request, 'ehf/form.html', _form_context(request, doc))
        # DIDOX_API_BASE is empty, so this never leaves the server.
        if getattr(settings, 'DIDOX_API_BASE', ''):
            pass
        doc.status = Document.ST_WAIT_PARTNER
        doc.is_draft = False
        doc.risk = Document.RISK_LOW
        doc.direction = Document.DIR_OUT
        doc.save(update_fields=['status', 'is_draft', 'risk', 'direction', 'updated_at'])
        messages.success(request, e['sent'])
        return redirect('ehf_outgoing')
    doc.status = Document.ST_DRAFT
    doc.is_draft = True
    doc.risk = Document.RISK_UNKNOWN
    if not doc.number:
        doc.number = f'QR-{doc.pk}'
    doc.save(update_fields=['status', 'is_draft', 'risk', 'number', 'updated_at'])
    messages.success(request, e['saved'])
    return redirect('ehf_edit', pk=doc.pk)


@require_http_methods(['GET', 'POST'])
def balance(request):
    ensure_seed()
    e = _e(request)
    org = org_profile()
    tab = request.GET.get('tab') or 'topup'
    if request.method == 'POST' and request.POST.get('action') == 'order':
        payload = payment_order_pdf(org, request.POST.get('amount') or '')
        response = HttpResponse(payload, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="tolov-topshiriqnomasi.pdf"'
        return response
    if request.method == 'POST':
        amount = _decimal(request.POST.get('amount'))
        last4 = ''.join(ch for ch in (request.POST.get('last4') or '') if ch.isdigit())[:4]
        kind = request.POST.get('card_kind') or SavedCard.KIND_PERSONAL
        if amount <= 0:
            messages.error(request, e['bal_need_sum'])
        elif len(last4) != 4:
            messages.error(request, e['bal_need_card'])
        else:
            SavedCard.objects.create(
                brand=(request.POST.get('brand') or '')[:32],
                last4=last4,
                kind=kind if kind in (SavedCard.KIND_PERSONAL, SavedCard.KIND_CORPORATE) else SavedCard.KIND_PERSONAL,
            )
            code = 'topup_corporate' if kind == SavedCard.KIND_CORPORATE else 'topup_personal'
            LedgerEntry.objects.create(amount=amount, service_code=code)
            messages.success(request, e[code])
            return redirect(reverse('ehf_balance') + '?tab=history')
    start, end = _parse_date(request.GET.get('date_from')), _parse_date(request.GET.get('date_to'))
    ledger = LedgerEntry.objects.all()
    if start:
        ledger = ledger.filter(created_at__date__gte=start)
    if end:
        ledger = ledger.filter(created_at__date__lte=end)
    paginator = Paginator(ledger, 10)
    page = paginator.get_page(request.GET.get('page') or 1)
    return render(request, 'ehf/balance.html', {
        'e': e,
        'org': org,
        'tab': 'history' if tab == 'history' else 'topup',
        'balance': LedgerEntry.balance(),
        'cards': SavedCard.objects.all()[:8],
        'page': page,
        'page_links': [(n, '?' + _qs(request, page=n, tab='history')) for n in paginator.page_range],
    })
