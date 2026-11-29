from django.shortcuts import render
from django.views.decorators.http import require_safe

from core.i18n_labels import get_labels, resolve_lang

# (tab key, translation key for the label)
INCOMING_TABS = [
    ('all', 'ehf_tab_all'),
    ('pending', 'st_pending'),
    ('signed', 'st_signed'),
    ('rejected', 'st_rejected'),
    ('cancelled', 'st_cancelled'),
]

# (filter key, translation key for the label)
CONTRACT_TABS = [
    ('active', 'st_active'),
    ('ended', 'st_ended'),
    ('cancelled', 'st_cancelled'),
]

# Demo rows. Statuses are translation keys; they are resolved per request.
DEMO_DOCS = [
    {
        'status_key': 'st_signed',
        'type': 'EHF',
        'counterparty': '"ORIENT TRADE" MChJ',
        'stir': '301112233',
        'number': 'EHF-9022',
        'contract': 'SH-12/26',
        'without_vat': '3 750 000',
        'vat': '750 000',
        'with_vat': '4 500 000',
        'created': '01.04.2026',
        'tab': 'signed',
    },
    {
        'status_key': 'st_pending',
        'type': 'Akt',
        'counterparty': '"SARDORBEK SERVIS" MChJ',
        'stir': '305556789',
        'number': 'AKT-77',
        'contract': 'SH-45/26',
        'without_vat': '1 000 000',
        'vat': '0',
        'with_vat': '1 000 000',
        'created': '10.04.2026',
        'tab': 'pending',
    },
]

DRAFT_ROWS = [
    {'type_key': 'ehf_doc_invoice', 'counterparty': 'Demo LLC', 'number': 'DRAFT-01', 'status_key': 'st_draft'},
    {'type_key': 'ehf_doc_contract', 'counterparty': 'Demo LLC', 'number': 'DRAFT-02', 'status_key': 'st_draft'},
]

CONTRACT_ROWS = [
    {'number': 'SH-12/26', 'party': '"ORIENT TRADE" MChJ', 'status_key': 'st_active', 'key': 'active'},
    {'number': 'SH-01/25', 'party': '"OLD PARTNER" MChJ', 'status_key': 'st_ended', 'key': 'ended'},
]


def _t(request):
    return get_labels(resolve_lang(request))


def _localize(rows, t):
    out = []
    for row in rows:
        item = dict(row)
        if 'status_key' in item:
            item['status'] = t[item.pop('status_key')]
        if 'type_key' in item:
            item['type'] = t[item.pop('type_key')]
        out.append(item)
    return out


@require_safe
def incoming(request):
    t = _t(request)
    tab = request.GET.get('tab', 'all')
    if tab not in dict(INCOMING_TABS):
        tab = 'all'
    docs = DEMO_DOCS if tab == 'all' else [d for d in DEMO_DOCS if d['tab'] == tab]
    tabs = [(key, t[label]) for key, label in INCOMING_TABS]
    return render(
        request,
        'ehf/incoming.html',
        {'rows': _localize(docs, t), 'tabs': tabs, 'active_tab': tab},
    )


@require_safe
def outgoing(request):
    t = _t(request)
    return render(request, 'ehf/outgoing.html', {'rows': _localize(DEMO_DOCS, t)})


@require_safe
def drafts(request):
    t = _t(request)
    return render(request, 'ehf/drafts.html', {'rows': _localize(DRAFT_ROWS, t)})


@require_safe
def contracts(request):
    t = _t(request)
    status = request.GET.get('status', 'active')
    if status != 'all' and status not in dict(CONTRACT_TABS):
        status = 'active'
    rows = CONTRACT_ROWS if status == 'all' else [r for r in CONTRACT_ROWS if r['key'] == status]
    tabs = [(key, t[label]) for key, label in CONTRACT_TABS]
    return render(
        request,
        'ehf/contracts.html',
        {'rows': _localize(rows, t), 'tabs': tabs, 'active_status': status},
    )


@require_safe
def archive(request):
    t = _t(request)
    return render(request, 'ehf/archive.html', {'rows': _localize(DEMO_DOCS, t)})
