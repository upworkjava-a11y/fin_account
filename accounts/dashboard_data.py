"""Demo figures for the dashboard and the SVG geometry to draw them."""

from datetime import date, datetime

MONTHS = {
    'uz': ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyn', 'Iyl', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek'],
    'ru': ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'],
    'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
}

# Millions of UZS, oldest month first.
REVENUE = [612, 645, 698, 671, 724, 758, 741, 789, 802, 776, 812, 853.2]
EXPENSES = [548, 571, 602, 598, 633, 652, 661, 684, 690, 681, 702, 727.7]
INFLOW = [590, 640, 705, 660, 730, 770, 735, 795, 815, 760, 820, 861]
OUTFLOW = [560, 585, 610, 605, 640, 655, 670, 690, 700, 690, 705, 731]

STRUCTURE = [
    ('db_cat_salary', 41, 'var(--fa-primary-600)'),
    ('db_cat_goods', 27, 'var(--fa-primary-400)'),
    ('db_cat_rent', 12, 'var(--fa-primary-200)'),
    ('db_cat_tax', 13, 'var(--fa-warning-solid)'),
    ('db_cat_other', 7, 'var(--fa-gray-300)'),
]

# (label key, day of month); the next occurrence from today is shown.
DEADLINES = [
    ('db_dl_pit', 15),
    ('db_dl_vat', 20),
    ('db_dl_stat', 25),
    ('db_dl_property', 28),
    ('db_dl_profit', 31),
]


def _fmt(value, lang):
    text = f'{value:,.1f}'
    if lang == 'en':
        return text
    return text.replace(',', '\u202f').replace('.', ',')


def _svg(obj):
    """SVG attributes need dot decimals; Django would localize raw numbers (54,7)."""
    if isinstance(obj, dict):
        return {key: _svg(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [_svg(value) for value in obj]
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (int, float)):
        return f'{obj:g}' if isinstance(obj, int) or obj == int(obj) else f'{obj:.1f}'
    return obj


def _sparkline(values, width=120, height=36):
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    step = width / (len(values) - 1)
    pts = [f'{i * step:.1f},{height - 3 - (v - lo) / span * (height - 6):.1f}' for i, v in enumerate(values)]
    return ' '.join(pts)


def _bars(labels, a, b, width=680, height=240):
    left, right, top, bottom = 44, 8, 12, 28
    plot_w, plot_h = width - left - right, height - top - bottom
    top_value = 1000
    group = plot_w / len(labels)
    bar_w = min(14, group * 0.28)
    grid = []
    for i in range(5):
        value = top_value * i / 4
        y = top + plot_h - value / top_value * plot_h
        grid.append({'y': round(y, 1), 'label': int(value)})
    groups = []
    for i, label in enumerate(labels):
        cx = left + group * i + group / 2
        ha = a[i] / top_value * plot_h
        hb = b[i] / top_value * plot_h
        groups.append({
            'label': label,
            'x_label': round(cx, 1),
            'a_x': round(cx - bar_w - 1.5, 1), 'a_y': round(top + plot_h - ha, 1), 'a_h': round(ha, 1),
            'b_x': round(cx + 1.5, 1), 'b_y': round(top + plot_h - hb, 1), 'b_h': round(hb, 1),
            'a': a[i], 'b': b[i],
        })
    return {
        'width': width, 'height': height, 'left': left, 'right': width - right,
        'base': top + plot_h, 'bar_w': round(bar_w, 1), 'grid': grid, 'groups': groups,
        'label_y': height - 8,
    }


def _lines(labels, a, b, width=680, height=200):
    left, right, top, bottom = 44, 20, 12, 28
    plot_w, plot_h = width - left - right, height - top - bottom
    lo, hi = 500, 900
    step = plot_w / (len(labels) - 1)

    def pts(values):
        return [(left + i * step, top + plot_h - (v - lo) / (hi - lo) * plot_h) for i, v in enumerate(values)]

    pa, pb = pts(a), pts(b)
    line_a = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pa)
    line_b = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pb)
    area_a = f'{left:.1f},{top + plot_h:.1f} ' + line_a + f' {pa[-1][0]:.1f},{top + plot_h:.1f}'
    grid = []
    for i in range(5):
        value = lo + (hi - lo) * i / 4
        grid.append({'y': round(top + plot_h - (value - lo) / (hi - lo) * plot_h, 1), 'label': int(value)})
    return {
        'width': width, 'height': height, 'left': left, 'right': width - right,
        'line_a': line_a, 'line_b': line_b, 'area_a': area_a, 'grid': grid,
        'labels': [{'x': round(left + i * step, 1), 'text': label} for i, label in enumerate(labels)],
        'label_y': height - 8,
        'last_a': {'x': round(pa[-1][0], 1), 'y': round(pa[-1][1], 1)},
        'last_b': {'x': round(pb[-1][0], 1), 'y': round(pb[-1][1], 1)},
    }


def _donut(t):
    radius = 52
    circumference = 2 * 3.14159265 * radius
    offset = 0.0
    segments = []
    for key, share, color in STRUCTURE:
        length = circumference * share / 100
        segments.append({
            'label': t[key], 'share': share, 'color': color,
            'dash': f'{max(length - 2, 0):.2f} {circumference:.2f}',
            'offset': f'{-offset:.2f}',
        })
        offset += length
    return {'radius': radius, 'segments': segments}


def _months_back(lang, today):
    names = MONTHS.get(lang, MONTHS['uz'])
    return [names[(today.month - 12 + i) % 12] for i in range(12)]


def _deadlines(t, today):
    items = []
    for key, day in DEADLINES:
        year, month = today.year, today.month
        last_day = _last_day(year, month)
        due = date(year, month, min(day, last_day))
        if due < today:
            month += 1
            if month > 12:
                month, year = 1, year + 1
            due = date(year, month, min(day, _last_day(year, month)))
        left = (due - today).days
        level = 'danger' if left <= 3 else 'warning' if left <= 10 else 'neutral'
        items.append({'label': t[key], 'date': due.strftime('%d.%m.%Y'), 'left': left, 'level': level})
    items.sort(key=lambda item: item['left'])
    return items


def _last_day(year, month):
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - date(year, month, 1)).days


def _ehf_waiting():
    try:
        from ehf.models import Document
        return Document.objects.filter(direction=Document.DIR_IN, status=Document.ST_WAIT_SELF).count()
    except Exception:  # noqa: BLE001 - dashboard must render even before EHF tables exist
        return 0


def build(t, lang):
    today = date.today()
    hour = datetime.now().hour
    hello = t['db_hello_morning'] if hour < 12 else t['db_hello_day'] if hour < 18 else t['db_hello_evening']
    months = _months_back(lang, today)
    net = [r - e for r, e in zip(REVENUE, EXPENSES)]
    tax = [62, 64, 70, 69, 74, 77, 79, 82, 85, 88, 101.6, 98.4]
    bank = [241, 248, 260, 255, 268, 277, 281, 289, 294, 288, 286.4, 312.5]

    def kpi(key, icon, series, tone, good_when_up=True):
        current, previous = series[-1], series[-2]
        delta = (current - previous) / previous * 100
        up = delta >= 0
        positive = up if good_when_up else not up
        return {
            'label': t[key], 'icon': icon, 'tone': tone,
            'value': _fmt(current, lang), 'unit': t['db_mln'],
            'delta': _fmt(abs(delta), lang), 'up': up, 'positive': positive,
            'spark': _sparkline(series),
        }

    kpis = [
        kpi('db_net_profit', 'trending-up', net, 'primary'),
        kpi('db_revenue', 'arrow-down-left', REVENUE, 'success'),
        kpi('db_expenses', 'arrow-up-right', EXPENSES, 'warning', good_when_up=False),
        kpi('db_tax_due', 'receipt', tax, 'danger', good_when_up=False),
        kpi('db_bank_balance', 'landmark', bank, 'info'),
    ]

    receivable, payable = 184.6, 132.9
    rp_max = max(receivable, payable)
    activity = [
        {'icon': 'file-check', 'tone': 'success', 'text': t['db_act_signed'], 'meta': 'HF-000128 · OOO "Uzbek Trade"', 'when': f'12 {t["db_min_ago"]}'},
        {'icon': 'send-horizontal', 'tone': 'primary', 'text': t['db_act_payment'], 'meta': '12,450,000.00' if lang == 'en' else '12\u202f450\u202f000,00', 'when': f'48 {t["db_min_ago"]}'},
        {'icon': 'users', 'tone': 'info', 'text': t['db_act_hired'], 'meta': 'Karimova Dilnoza', 'when': f'3 {t["db_hours_ago"]}'},
        {'icon': 'landmark', 'tone': 'neutral', 'text': t['db_act_statement'], 'meta': 'Ipoteka bank · 01.12–06.12', 'when': f'5 {t["db_hours_ago"]}'},
        {'icon': 'calculator', 'tone': 'warning', 'text': t['db_act_payroll'], 'meta': '48 ta xodim' if lang == 'uz' else ('48 сотрудников' if lang == 'ru' else '48 employees'), 'when': t['db_yesterday']},
    ]

    return {
        'hello': hello,
        'today': today,
        'kpis': kpis,
        'bars': _svg(_bars(months, REVENUE, EXPENSES)),
        'lines': _svg(_lines(months, INFLOW, OUTFLOW)),
        'donut': _svg(_donut(t)),
        'deadlines': _deadlines(t, today),
        'ehf_waiting': _ehf_waiting(),
        'activity': activity,
        'rp': {
            'receivable': _fmt(receivable, lang), 'payable': _fmt(payable, lang),
            'receivable_pct': round(receivable / rp_max * 100), 'payable_pct': round(payable / rp_max * 100),
        },
    }
