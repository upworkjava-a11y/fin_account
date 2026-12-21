"""Payroll / tabel helpers (HR3 TZ)."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Q

from .models import (
    Employee,
    EmployeeMonthSnapshot,
    PayrollMonthCalendar,
    PayrollRow,
    ProductionCalendarDay,
    Workplace,
)

MONTH_NAMES_UZ = [
    '',
    'Yanvar',
    'Fevral',
    'Mart',
    'Aprel',
    'May',
    'Iyun',
    'Iyul',
    'Avgust',
    'Sentabr',
    'Oktabr',
    'Noyabr',
    'Dekabr',
]

SECTIONS = [
    ('summary', 'Maosh jami hisobi'),
    ('employee', 'Xodim ma’lumoti'),
    ('calendar', 'Kalendar'),
    ('tabel', 'Tabel'),
    ('leave', 'Mehnat ta’tili'),
    ('sick', 'Vaqtincha mehnatga layoqatsizlik'),
    ('trip', 'Xizmat safari'),
    ('bonus', 'Ustamalar va mukofotlar'),
    ('aid', 'Moddiy yordam va bo‘naklar'),
    ('tax', 'Soliq hisob-kitoblari'),
    ('deduct', 'Maoshdan ushlanmalar'),
    ('jshds', 'JShDS forma'),
]

from .payroll_calc import (  # noqa: E402  (single source of reference tables)
    ADVANCE_TYPES,
    AID_BASES,
    AID_METHODS,
    AID_TYPES,
    BONUS_BASES as BONUS_CALC_BASES,
)


def money(value) -> Decimal:
    try:
        return Decimal(str(value or 0)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:
        return Decimal('0.00')


def live_years(today: date | None = None) -> list[int]:
    today = today or date.today()
    return [today.year, today.year - 1, today.year - 2]


def month_days(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def count_weekends(year: int, month: int, *, six_day: bool) -> int:
    """Rest days from Sat/Sun (5-day) or only Sun (6-day)."""
    total = 0
    for day in range(1, month_days(year, month) + 1):
        wd = date(year, month, day).weekday()  # Mon=0 .. Sun=6
        if six_day:
            if wd == 6:
                total += 1
        else:
            if wd >= 5:
                total += 1
    return total


WEEKDAY_NAMES_UZ = ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya']


def _legal_days(year: int, month: int) -> tuple[dict, dict, dict, dict]:
    """Official days of the month for week types 5 / 6.

    Returns (off5, off6, worked5, worked6) as ``{day: name}``; empty dicts for years the
    production calendar has no rows for.
    """
    off = {'5': {}, '6': {}}
    worked = {'5': {}, '6': {}}
    rows = ProductionCalendarDay.objects.filter(date__year=year, date__month=month)
    for row in rows:
        target = off if row.kind in ProductionCalendarDay.OFF_KINDS else worked
        for wk in ('5', '6'):
            if row.applies_to in ('all', wk):
                target[wk][row.date.day] = row.name_uz or dict(ProductionCalendarDay.KIND_CHOICES).get(row.kind, '')
    return off['5'], off['6'], worked['5'], worked['6']


def calendar_has_data(year: int) -> bool:
    return ProductionCalendarDay.objects.filter(date__year=year).exists()


def _manual_days(cal: PayrollMonthCalendar | None) -> tuple[list[int], list[int]]:
    """Manually chosen extra rest days (a saved row without days equals no row)."""
    if not cal:
        return [], []
    return sorted({int(d) for d in (cal.extra_days_5 or [])}), sorted({int(d) for d in (cal.extra_days_6 or [])})


def calendar_stats(year: int, month: int, cal: PayrollMonthCalendar | None = None) -> dict:
    """Work-day counts for a 5- and 6-day week.

    Non-working = weekly rest (not a worked weekend) + official days off + manual extra days,
    each calendar day counted once. ``rest_N`` = automatic rest (weekly + official),
    ``extra_N`` = manual days that are not already rest.
    """
    total = month_days(year, month)
    off5, off6, worked5, worked6 = _legal_days(year, month)
    manual5, manual6 = _manual_days(cal)
    out: dict = {'total_days': total, 'has_official': calendar_has_data(year)}
    for wk, off, worked, manual in (('5', off5, worked5, manual5), ('6', off6, worked6, manual6)):
        auto_rest: set[int] = set()
        for day in range(1, total + 1):
            wd = date(year, month, day).weekday()
            weekly = wd == 6 or (wd == 5 and wk == '5')
            if (weekly and day not in worked) or day in off:
                auto_rest.add(day)
        extra = {d for d in manual if 1 <= d <= total and d not in auto_rest}
        out.update(
            {
                f'rest_{wk}': len(auto_rest),
                f'extra_{wk}': len(extra),
                f'extra_days_{wk}': manual,
                f'work_{wk}': total - len(auto_rest) - len(extra),
                f'rest_set_{wk}': sorted(auto_rest | extra),
                f'auto_rest_{wk}': sorted(auto_rest),
                f'legal_days_{wk}': [{'day': d, 'name': off[d]} for d in sorted(off)],
                f'worked_days_{wk}': [{'day': d, 'name': worked[d]} for d in sorted(worked)],
            }
        )
    return out


def calendar_grid(year: int, month: int, cal: PayrollMonthCalendar | None = None) -> dict:
    """Build a Windows-style month grid (weeks of Mon..Sun)."""
    stats = calendar_stats(year, month, cal)
    extra5 = set(stats['extra_days_5'])
    extra6 = set(stats['extra_days_6'])
    auto5 = set(stats['auto_rest_5'])
    auto6 = set(stats['auto_rest_6'])
    legal = {h['day']: h['name'] for h in stats['legal_days_5']} | {h['day']: h['name'] for h in stats['legal_days_6']}
    today = date.today()
    first_wd = date(year, month, 1).weekday()  # Mon=0
    total = stats['total_days']
    cells: list[dict | None] = [None] * first_wd
    for day in range(1, total + 1):
        d = date(year, month, day)
        wd = d.weekday()
        rest5 = day in auto5 or day in extra5
        cells.append(
            {
                'day': day,
                'weekday': wd,
                'name': WEEKDAY_NAMES_UZ[wd],
                'is_sat': wd == 5,
                'is_sun': wd == 6,
                'is_weekend_5': day in auto5,
                'is_weekend_6': day in auto6,
                'is_legal': day in legal,
                'legal_name': legal.get(day, ''),
                'auto_rest_5': day in auto5,
                'auto_rest_6': day in auto6,
                'is_extra_5': day in extra5,
                'is_extra_6': day in extra6,
                'is_extra': day in extra5 or day in extra6,
                'is_today': d == today,
                'is_work_5': not rest5,
                'is_work_6': day not in auto6 and day not in extra6,
            }
        )
    while len(cells) % 7:
        cells.append(None)
    weeks = [cells[i : i + 7] for i in range(0, len(cells), 7)]
    return {
        'weekday_names': WEEKDAY_NAMES_UZ,
        'weeks': weeks,
        'stats': stats,
    }

def active_employees(q: str = '', dept_id: int | None = None, year: int | None = None, month: int | None = None):
    """Employees of a payroll month by hire / dismissal dates (defaults to the current month)."""
    from . import payroll_calc

    today = date.today()
    return payroll_calc.roster(year or today.year, month or today.month, q, dept_id)


def ensure_snapshots(year: int, month: int):
    """Create the frozen Xodim ma'lumoti rows for the month if missing (never overwrites)."""
    from . import payroll_calc

    payroll_calc.ensure_snapshots(year, month)


def ensure_payroll_rows(year: int, month: int):
    """Real months start empty: only the snapshots are created. Demo data lives in `seed_hr_demo`."""
    ensure_snapshots(year, month)


def department_tree(departments):
    """Build nested list for personnel UI: [{dept, depth, children...}] flattened.

    Each row also carries seat stats (HR4 A4):
      seats / occupied / vacant  — this node only
      tree_seats / tree_occupied / tree_vacant — node + all descendants
    """
    from django.db.models import Count, Q

    from .models import Workplace

    by_parent: dict = {}
    for d in departments:
        by_parent.setdefault(d.parent_id, []).append(d)
    for kids in by_parent.values():
        kids.sort(key=lambda x: (x.sort_order, x.id))

    rows = []

    def walk(parent_id, depth, guides):
        kids = by_parent.get(parent_id, [])
        for index, d in enumerate(kids):
            last = index == len(kids) - 1
            # depth 1 is a direct child of «Bo‘linma mavjud emas» and stays a top folder.
            # A deeper node is a bo‘lim inside its parent bo‘linma.
            nested = depth > 1
            row_guides = list(guides) + (['end' if last else 'branch'] if nested else [])
            child_guides = list(guides) + ([] if last else ['line']) if nested else []
            rows.append({'dept': d, 'depth': depth, 'tree_guides': row_guides})
            walk(d.id, depth + 1, child_guides)

    # Roots: is_none first, then orphans
    roots = [d for d in departments if d.is_none]
    if not roots:
        roots = [d for d in departments if d.parent_id is None]
    for root in roots:
        rows.append({'dept': root, 'depth': 0, 'tree_guides': []})
        walk(root.id, 1, [])
    # Any disconnected nodes
    seen = {r['dept'].id for r in rows}
    for d in departments:
        if d.id not in seen:
            rows.append({'dept': d, 'depth': 0, 'tree_guides': []})

    own = {
        row['department_id']: row
        for row in Workplace.objects.filter(closed_at__isnull=True).values('department_id').annotate(
            seats=Count('id'),
            occupied=Count('id', filter=Q(status=Workplace.STATUS_OCCUPIED)),
            vacant=Count('id', filter=Q(status=Workplace.STATUS_VACANT)),
        )
    }
    children_of: dict = {}
    for d in departments:
        children_of.setdefault(d.parent_id, []).append(d.id)

    memo: dict = {}

    def rollup(dept_id: int) -> tuple[int, int, int]:
        if dept_id in memo:
            return memo[dept_id]
        base = own.get(dept_id, {})
        seats = int(base.get('seats') or 0)
        occupied = int(base.get('occupied') or 0)
        vacant = int(base.get('vacant') or 0)
        for child_id in children_of.get(dept_id, []):
            cs, co, cv = rollup(child_id)
            seats += cs
            occupied += co
            vacant += cv
        memo[dept_id] = (seats, occupied, vacant)
        return memo[dept_id]

    for row in rows:
        dept_id = row['dept'].id
        base = own.get(dept_id, {})
        row['seats'] = int(base.get('seats') or 0)
        row['occupied'] = int(base.get('occupied') or 0)
        row['vacant'] = int(base.get('vacant') or 0)
        ts, to, tv = rollup(dept_id)
        row['tree_seats'] = ts
        row['tree_occupied'] = to
        row['tree_vacant'] = tv
        row['has_children'] = bool(children_of.get(dept_id))
        row['parent_id'] = row['dept'].parent_id or 0
        # «Bo‘linma mavjud emas» is its own folder. Departments created directly
        # under it stay at the same level. Indent only a department placed
        # inside another department. depth 1 is a child of the root.
        depth = row['depth']
        row['display_depth'] = 0 if row['dept'].is_none or depth <= 1 else depth - 1
        row['tree_parent_id'] = 0 if row['dept'].is_none or depth <= 1 else (row['dept'].parent_id or 0)
        row['show_children'] = row['has_children'] and not row['dept'].is_none
        row['kind'] = 'bolinma' if row['show_children'] else 'bolim'
        row.setdefault('tree_guides', [])
        kids = 0
        stack = list(children_of.get(dept_id, []))
        while stack:
            child = stack.pop()
            kids += 1
            stack.extend(children_of.get(child, []))
        row['close_children'] = kids
        row['close_seats'] = ts
    return rows
