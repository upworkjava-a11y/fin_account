"""HR dashboard data + inline-SVG charts (HR5 TZ §5). Numbers come from :mod:`hr.payroll_calc`."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO

from django.utils.html import escape
from django.utils.safestring import mark_safe
from openpyxl import Workbook
from openpyxl.styles import Font

from . import payroll_calc as calc
from .models import Department, Employee, PayrollPeriod
from .payroll import MONTH_NAMES_UZ, live_years

ZERO = Decimal('0')
SCOPES = [('company', 'Korxona'), ('division', 'Bo‘linma'), ('dept', 'Bo‘lim'), ('employee', 'Xodim')]
YEAR_COLORS = ['#2e9e5b', '#5aa9e6', '#1f3b73']

KPI_DEFS = [
    ('jami', 'Hisoblangan daromad'),
    ('bonus', 'Ustamalar va mukofotlar'),
    ('leave', 'Mehnat ta’tili'),
    ('aid', 'Moddiy yordam'),
    ('mand', 'Majburiy ushlanmalar'),
    ('app', 'Ariza asosidagi ushlanmalar'),
    ('jshds', 'JShDS'),
    ('inps', 'INPS (JShDS tarkibida)'),
    ('yait', 'YAIT (ish beruvchi xarajati)'),
    ('paid', 'To‘langan ish haqi'),
    ('avg', 'O‘rtacha oylik (xodimga)'),
    ('headcount', 'Xodimlar soni'),
]
KPI_EXTRA = [
    ('sick', 'Vaqtincha mehnatga layoqatsizlik nafaqasi'),
    ('trip', 'Xizmat safari to‘lovlari'),
    ('close_company', 'Korxona qarzi (yil oxiri)'),
    ('close_employee', 'Xodim qarzi (yil oxiri)'),
    ('employer_cost', 'Jami ish beruvchi xarajati'),
]
COUNT_KEYS = {'headcount'}


# ---- scope helpers ----------------------------------------------------------------------------


def department_options():
    return list(Department.objects.exclude(is_none=True).order_by('sort_order', 'id'))


def descendants(dept_id: int) -> set[int]:
    by_parent: dict = {}
    for d in Department.objects.all():
        by_parent.setdefault(d.parent_id, []).append(d.id)
    out, stack = {dept_id}, [dept_id]
    while stack:
        cur = stack.pop()
        for child in by_parent.get(cur, []):
            if child not in out:
                out.add(child)
                stack.append(child)
    return out


def division_options():
    """Departments that have child departments (Bo‘linma = node + all descendants)."""
    parents = set(Department.objects.exclude(parent__isnull=True).values_list('parent_id', flat=True))
    return [d for d in department_options() if d.id in parents]


def _dept_of(res) -> int | None:
    return res['employee'].workplace.department_id


def _in_scope(res, scope: str, ids: set[int] | None, emp_id: int | None) -> bool:
    if scope == 'employee':
        return emp_id is None or res['emp_id'] == emp_id
    if scope in ('division', 'dept'):
        return _dept_of(res) in (ids or set())
    return True


# ---- aggregation ------------------------------------------------------------------------------


def _month_row(rows: list[dict]) -> dict:
    s = lambda f: sum((f(r) for r in rows), ZERO)  # noqa: E731
    trips = [ln for r in rows for ln in r['trip']['lines'] if ln.get('days') or ln.get('total')]
    return {
        'jami': s(lambda r: r['summary']['jami']),
        'tabel': s(lambda r: r['summary']['tabel']),
        'bonus': s(lambda r: r['summary']['bonus']),
        'leave': s(lambda r: r['summary']['leave']),
        'sick': s(lambda r: r['summary']['sick']),
        'trip': s(lambda r: r['summary']['trip']),
        'aid': s(lambda r: r['summary']['aid']),
        'mand': s(lambda r: r['deduct']['mandatory_total']),
        'app': s(lambda r: r['deduct']['by_app_total']),
        'deduct': s(lambda r: r['summary']['deduct']),
        'jshds': s(lambda r: r['summary']['jshds']),
        'inps': s(lambda r: r['summary']['inps']),
        'yait': s(lambda r: r['summary']['yait']),
        'net': s(lambda r: r['summary']['net']),
        'paid': s(lambda r: r['summary']['paid_total']),
        'close_company': s(lambda r: r['summary']['close_company']),
        'close_employee': s(lambda r: r['summary']['close_employee']),
        'headcount': Decimal(len(rows)),
        'trip_count': Decimal(len(trips)),
        'trip_days': sum((Decimal(str(ln.get('days') or 0)) for ln in trips), ZERO),
        'trip_total': sum((ln['total'] for ln in trips), ZERO),
        'rows': len(rows),
    }


def _year_totals(months: dict[int, dict]) -> dict:
    keys = list(_month_row([]).keys())  # same keys even when the year has no data
    out = {k: ZERO for k in keys}
    for m in sorted(months):
        for k in keys:
            out[k] += months[m][k]
    if months:
        last = months[max(months)]
        out['headcount'] = last['headcount']
        out['close_company'] = last['close_company']
        out['close_employee'] = last['close_employee']
        person_months = sum((months[m]['rows'] for m in months), 0)
        out['avg'] = (out['jami'] / person_months).quantize(Decimal('0.01')) if person_months else ZERO
    else:
        out['avg'] = ZERO
    out['employer_cost'] = out['jami'] + out['yait']
    return out


def _span(year: int, compare_all: bool, today: date):
    years = sorted(live_years(today))
    first = calc.first_data_month((today.year, today.month), max_back=10_000)
    start = max(first, (years[0], 1))
    if compare_all or year == today.year:
        upto = (today.year, today.month)
    else:
        upto = (year, 12)
    return years, start, upto


def build(year: int, *, scope='company', unit_id=None, emp_id=None, compare_all=True, approved_only=False,
          q: str = '', today: date | None = None) -> dict:
    today = today or date.today()
    years, start, upto = _span(year, compare_all, today)
    series = calc.compute_series(upto[0], upto[1], start=start)
    approved = set(PayrollPeriod.objects.filter(approved=True).values_list('year', 'month'))
    chart_years = years if compare_all else [year]

    ids = None
    title = f'Korxona kesimida · {year}-yil'
    if scope in ('division', 'dept') and unit_id:
        ids = descendants(unit_id) if scope == 'division' else {unit_id}
        dept = Department.objects.filter(pk=unit_id).first()
        title = f'«{dept.name_uz if dept else "?"}» kesimida · {year}-yil'
    elif scope in ('division', 'dept'):
        ids = set()
    if scope == 'employee' and emp_id:
        emp = Employee.objects.filter(pk=emp_id).first()
        title = f'Xodim: {emp.full_name if emp else "?"} · {year}-yil'
    elif scope == 'employee':
        title = f'Xodimlar · {year}-yil'

    per_year: dict[int, dict[int, dict]] = {}
    for y in chart_years:
        months: dict[int, dict] = {}
        for m in range(1, 13):
            if (y, m) not in series or (y, m) > upto:
                continue
            if approved_only and (y, m) not in approved:
                continue
            rows = [r for r in series[(y, m)].values() if _in_scope(r, scope, ids, emp_id)]
            if rows:
                months[m] = _month_row(rows)
        per_year[y] = months

    sel_months = per_year.get(year, {})
    totals = _year_totals(sel_months)
    unapproved = [m for m in sel_months if (year, m) not in approved]

    data = {
        'year': year,
        'years': years,
        'scope': scope,
        'unit_id': unit_id,
        'emp_id': emp_id,
        'title': title,
        'totals': totals,
        'kpis': [(k, label, totals.get(k, ZERO), k in COUNT_KEYS) for k, label in KPI_DEFS],
        'kpis_extra': [(k, label, totals.get(k, ZERO), False) for k, label in KPI_EXTRA],
        'estimated': bool(unapproved),
        'unapproved_count': len(unapproved),
        'has_data': bool(sel_months) and not (scope == 'employee' and not emp_id),
        'per_year': per_year,
        'trip': {
            'count': totals.get('trip_count', ZERO),
            'days': totals.get('trip_days', ZERO),
            'total': totals.get('trip_total', ZERO),
        },
        'trip_by_year': [(y, _year_totals(per_year[y]).get('trip_total', ZERO) if per_year[y] else None) for y in chart_years],
        'monthly': [
            (m, MONTH_NAMES_UZ[m], sel_months.get(m)) for m in range(1, 13)
        ],
        'tax_mix': [('JShDS', totals['jshds']), ('INPS', totals['inps']), ('YAIT', totals['yait'])],
        'bonus_mix': [
            ('Ustamalar', sum((r['bonus']['ustama'] for mm in range(1, 13) if (year, mm) in series
                               for r in series[(year, mm)].values() if _in_scope(r, scope, ids, emp_id)
                               and mm in sel_months), ZERO)),
            ('Mukofotlar', sum((r['bonus']['mukofot'] for mm in range(1, 13) if (year, mm) in series
                                for r in series[(year, mm)].values() if _in_scope(r, scope, ids, emp_id)
                                and mm in sel_months), ZERO)),
        ],
    }
    data['chart_line'] = line_chart({y: per_year[y] for y in chart_years}, years)
    data['chart_trips'] = bar_chart(data['trip_by_year'])
    data['chart_headcount'] = line_chart(
        {year: {m: {'jami': v['headcount']} for m, v in sel_months.items()}}, years, key='jami', money=False, single_color='#1f3b73'
    )

    # ---- tables ---------------------------------------------------------------------------------
    year_rows = {}
    for m in range(1, 13):
        for r in series.get((year, m), {}).values():
            if m in sel_months:
                year_rows.setdefault(r['emp_id'], {})[m] = r

    if scope == 'company':
        data['units'] = _unit_table(year_rows, None)
    elif scope in ('division', 'dept') and unit_id:
        children = list(Department.objects.filter(parent_id=unit_id).order_by('sort_order', 'id'))
        data['units'] = _unit_table(year_rows, children) if children else []
        data['unit_note'] = 'Quyi bo‘linmalar' if children else ''
    if scope == 'employee':
        data['employees'] = _employee_table(year_rows, q)
        if emp_id and emp_id in year_rows:
            data['panel'] = _employee_panel(year_rows[emp_id], totals)
    return data


def _unit_table(year_rows: dict[int, dict[int, dict]], children) -> list[dict]:
    """One row per (child) department with year totals of its subtree."""
    if children is None:
        children = [d for d in department_options() if d.parent_id is None or d.parent.is_none]
    out = []
    for dept in children:
        ids = descendants(dept.id)
        emp_rows = [(eid, months) for eid, months in year_rows.items() if _dept_of(next(iter(months.values()))) in ids]
        if not emp_rows:
            continue
        s = lambda f: sum((f(r) for _, months in emp_rows for r in months.values()), ZERO)  # noqa: E731
        pm = sum(len(months) for _, months in emp_rows)
        jami = s(lambda r: r['summary']['jami'])
        out.append(
            {
                'id': dept.id,
                'name': dept.name_uz,
                'headcount': len(emp_rows),
                'jami': jami,
                'avg': (jami / pm).quantize(Decimal('0.01')) if pm else ZERO,
                'bonus': s(lambda r: r['summary']['bonus']),
                'deduct': s(lambda r: r['summary']['deduct']),
                'tax': s(lambda r: r['summary']['jshds']) + s(lambda r: r['summary']['yait']),
            }
        )
    out.sort(key=lambda x: -x['jami'])
    return out


def _employee_table(year_rows, q: str) -> list[dict]:
    q = (q or '').strip().lower()
    out = []
    for eid, months in year_rows.items():
        last = months[max(months)]
        name = last['snap'].full_name
        if q and q not in name.lower() and q not in (last['snap'].pinfl or ''):
            continue
        jami = sum((r['summary']['jami'] for r in months.values()), ZERO)
        out.append(
            {
                'id': eid,
                'name': name,
                'dept': last['snap'].department_name,
                'position': last['snap'].position,
                'tabel': last['info']['tabel_number'],
                'months': len(months),
                'jami': jami,
                'avg': (jami / len(months)).quantize(Decimal('0.01')),
            }
        )
    out.sort(key=lambda x: -x['jami'])
    return out


def _employee_panel(months: dict[int, dict], totals: dict) -> dict:
    rows = []
    for m in range(1, 13):
        r = months.get(m)
        if not r:
            rows.append({'m': m, 'name': MONTH_NAMES_UZ[m], 'r': None})
            continue
        s = r['summary']
        rows.append(
            {
                'm': m,
                'name': MONTH_NAMES_UZ[m],
                'r': r,
                'tabel': s['tabel'], 'leave': s['leave'], 'sick': s['sick'], 'trip': s['trip'],
                'bonus': s['bonus'], 'aid': s['aid'], 'jami': s['jami'], 'jshds': s['jshds'],
                'deduct': s['deduct'], 'net': s['net'], 'paid': s['paid_total'],
                'close_company': s['close_company'], 'close_employee': s['close_employee'],
            }
        )
    keys = ['tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'jami', 'jshds', 'deduct', 'net', 'paid']
    total = {k: sum((x[k] for x in rows if x['r']), ZERO) for k in keys}
    live = [x for x in rows if x['r']]
    total['avg'] = (total['jami'] / len(live)).quantize(Decimal('0.01')) if live else ZERO
    total['leave_days'] = sum((x['r']['leave']['total_days'] for x in live), ZERO)
    total['sick_days'] = sum((x['r']['sick']['days'] for x in live), ZERO)
    total['trips'] = sum((len([ln for ln in x['r']['trip']['lines'] if ln.get('days')]) for x in live), 0)
    return {'rows': rows, 'total': total}


# ---- SVG charts ---------------------------------------------------------------------------------


def _nice_max(v: float) -> float:
    if v <= 0:
        return 1.0
    mag = 10 ** (len(str(int(v))) - 1)
    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= step * mag:
            return step * mag
    return 10 * mag


def _fmt_short(v: float) -> str:
    # language-neutral suffixes (M / K) so SVG axis labels need no translation
    if v >= 1_000_000:
        return f'{v / 1_000_000:.1f}'.rstrip('0').rstrip('.') + 'M'
    if v >= 1_000:
        return f'{v / 1_000:.0f}K'
    return f'{v:.0f}'


def _no_data():
    return mark_safe('<div class="dash-empty">Ma’lumot yo‘q</div>')


def line_chart(per_year, years, key='jami', money=True, single_color=None):
    W, H, L, R, T, B = 760, 300, 64, 16, 16, 40
    pts_all = [float(v[key]) for ymonths in per_year.values() for v in ymonths.values()]
    if not pts_all or max(pts_all) <= 0:
        return _no_data()
    top = _nice_max(max(pts_all + [0]))
    pw, ph = W - L - R, H - T - B

    def x(m):
        return L + pw * (m - 1) / 11

    def y(v):
        return T + ph - ph * v / top

    parts = [f'<svg viewBox="0 0 {W} {H}" class="dash-svg" role="img" aria-label="Dinamika">']
    for i in range(5):
        val = top * i / 4
        yy = y(val)
        parts.append(f'<line x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e3e8ef"/>')
        parts.append(f'<text x="{L - 6}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{_fmt_short(val)}</text>')
    for m in range(1, 13):
        parts.append(f'<text x="{x(m):.1f}" y="{H - 16}" text-anchor="middle" font-size="10" fill="#64748b">{MONTH_NAMES_UZ[m][:3]}</text>')
    legend_x = L
    for idx, (yr, months) in enumerate(per_year.items()):
        color = single_color or YEAR_COLORS[years.index(yr) % 3 if yr in years else idx % 3]
        seg: list[str] = []
        for m in range(1, 13):
            if m in months:
                seg.append(f'{x(m):.1f},{y(float(months[m][key])):.1f}')
            elif seg:
                parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{" ".join(seg)}"/>')
                seg = []
        if seg:
            parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{" ".join(seg)}"/>')
        for m in months:
            parts.append(
                f'<circle cx="{x(m):.1f}" cy="{y(float(months[m][key])):.1f}" r="3.2" fill="{color}">'
                f'<title>{yr} {MONTH_NAMES_UZ[m]}: {float(months[m][key]):,.0f}</title></circle>'.replace(',', ' ')
            )
        parts.append(f'<rect x="{legend_x}" y="{H - 8}" width="10" height="4" fill="{color}"/>')
        parts.append(f'<text x="{legend_x + 14}" y="{H - 3}" font-size="11" fill="#334155">{escape(str(yr))}</text>')
        legend_x += 64
    parts.append('</svg>')
    return mark_safe(''.join(parts))


def bar_chart(pairs):
    vals = [float(v) for _, v in pairs if v is not None]
    if not pairs or not vals or max(vals) <= 0:
        return _no_data()
    top = _nice_max(max(vals + [0]))
    W, H, L, T, B = 360, 220, 48, 20, 34
    pw, ph = W - L - 10, H - T - B
    n = len(pairs)
    slot = pw / n
    parts = [f'<svg viewBox="0 0 {W} {H}" class="dash-svg" role="img" aria-label="Safar xarajatlari">']
    for i in range(5):
        val = top * i / 4
        yy = T + ph - ph * val / top
        parts.append(f'<line x1="{L}" x2="{W - 10}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e3e8ef"/>')
        parts.append(f'<text x="{L - 5}" y="{yy + 4:.1f}" text-anchor="end" font-size="10" fill="#64748b">{_fmt_short(val)}</text>')
    for idx, (yr, v) in enumerate(pairs):
        cx = L + slot * idx + slot / 2
        color = YEAR_COLORS[idx % 3] if n > 1 else YEAR_COLORS[2]
        if v is not None:
            h = ph * float(v) / top
            parts.append(f'<rect x="{cx - 24:.1f}" y="{T + ph - h:.1f}" width="48" height="{h:.1f}" rx="4" fill="{color}"/>')
            parts.append(f'<text x="{cx:.1f}" y="{T + ph - h - 5:.1f}" text-anchor="middle" font-size="11" fill="#334155">{_fmt_short(float(v))}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{H - 12}" text-anchor="middle" font-size="11" fill="#334155">{yr}</text>')
    parts.append('</svg>')
    return mark_safe(''.join(parts))


# ---- Excel ------------------------------------------------------------------------------------


def export_workbook(data: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = 'KPI'
    ws.append([data['title']])
    ws['A1'].font = Font(bold=True)
    ws.append(['Ko‘rsatkich', 'Qiymat'])
    for _, label, value, _count in data['kpis'] + data['kpis_extra']:
        ws.append([label, float(value)])
    ws.append(['Xizmat safarlari soni', float(data['trip']['count'])])
    ws.append(['Safar kunlari', float(data['trip']['days'])])
    ws.append(['Safar xarajatlari', float(data['trip']['total'])])
    ws.column_dimensions['A'].width = 44
    ws.column_dimensions['B'].width = 20

    ws2 = wb.create_sheet('Oylik dinamika')
    years = sorted(data['per_year'])
    ws2.append(['Oy'] + [f'{y} — daromad' for y in years] + [f'{data["year"]} — JShDS', f'{data["year"]} — qo‘liga'])
    for m in range(1, 13):
        row = [MONTH_NAMES_UZ[m]]
        for y in years:
            v = data['per_year'][y].get(m)
            row.append(float(v['jami']) if v else None)
        sel = data['per_year'].get(data['year'], {}).get(m)
        row += [float(sel['jshds']) if sel else None, float(sel['net']) if sel else None]
        ws2.append(row)
    ws2.column_dimensions['A'].width = 14

    if data.get('units'):
        ws3 = wb.create_sheet('Bo‘linmalar')
        ws3.append(['Bo‘linma / bo‘lim', 'Xodimlar', 'Daromad', 'O‘rtacha oylik', 'Ustama+mukofot', 'Ushlanma', 'Soliq (JShDS+YAIT)'])
        for u in data['units']:
            ws3.append([u['name'], u['headcount'], float(u['jami']), float(u['avg']), float(u['bonus']), float(u['deduct']), float(u['tax'])])
    if data.get('employees'):
        ws4 = wb.create_sheet('Xodimlar')
        ws4.append(['Tabel №', 'Xodim', 'Bo‘lim', 'Lavozim', 'Oylar', 'Yillik daromad', 'O‘rtacha oylik'])
        for e in data['employees']:
            ws4.append([e['tabel'], e['name'], e['dept'], e['position'], e['months'], float(e['jami']), float(e['avg'])])
    if data.get('panel'):
        ws5 = wb.create_sheet('Xodim — yil')
        ws5.append(['Oy', 'Tabel', 'Ta’til', 'VML', 'Safar', 'Ustama/mukofot', 'Moddiy yordam', 'Jami daromad', 'JShDS', 'Ushlanma', 'Qo‘liga', 'To‘langan'])
        for r in data['panel']['rows']:
            if r['r']:
                ws5.append([r['name'], *[float(r[k]) for k in ('tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'jami', 'jshds', 'deduct', 'net', 'paid')]])
        t = data['panel']['total']
        ws5.append(['Jami', *[float(t[k]) for k in ('tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'jami', 'jshds', 'deduct', 'net', 'paid')]])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
