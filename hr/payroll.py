"""Payroll / tabel helpers (HR3 TZ)."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Q

from .models import (
    Employee,
    EmployeeMonthSnapshot,
    PayrollArchiveFile,
    PayrollMonthCalendar,
    PayrollRow,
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

AID_TYPES = [
    "1-Xodimning oila a’zosi vafoti munosabati bilan",
    "2-Xodim vafot etganda uning oila a’zolariga",
    "3-Farzand tug‘ilishi munosabati bilan",
    "4-Xodimning nikohi munosabati bilan",
    "5-Xodim yoki farzandini davolash uchun",
    "6-Mehnatda mayib bo‘lish yoki kasb kasalligi munosabati bilan",
    "7-Pensiyaga chiqish munosabati bilan",
    "8-Qishloq xo‘jaligi mahsulotlarini xarid qilish uchun",
    "9-Mehnat ta’tiliga chiqish munosabati bilan",
    "10-Boshqa moddiy yordam",
]

AID_BASES = ['1-Oklad', '2-O‘rtacha daromad', '3-Aniq summa']
AID_METHODS = ['1-foiz', '2-baravar']
# Ustama / mukofot hisoblash tartibi (mockup dropdowns)
BONUS_CALC_BASES = ['Oklad', 'O‘rtacha daromad']
ADVANCE_TYPES = [
    '1-Ish haqi avansi',
    '2-Xodimga berilgan qaytariladigan qarz',
    '3-Xo‘jalik xarajatlari uchun berilgan avans',
    '4-Xizmat safari uchun berilgan avans',
    '5-Boshqa qaytariladigan bo‘nak',
]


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


def _default_extra_days(year: int, month: int, cal: PayrollMonthCalendar | None) -> tuple[list[int], list[int]]:
    """Resolve extra rest day lists; Dec defaults to the 31st when unset (TZ example)."""
    if cal and (cal.extra_days_5 or cal.extra_days_6):
        return list(cal.extra_days_5 or []), list(cal.extra_days_6 or [])
    extra5 = cal.extra_rest_5 if cal else 0
    extra6 = cal.extra_rest_6 if cal else 0
    if cal is None and month == 12:
        extra5 = extra5 or 1
        extra6 = extra6 or 1
    days5: list[int] = []
    days6: list[int] = []
    last = month_days(year, month)
    if extra5 and month == 12:
        days5 = [last]
    if extra6 and month == 12:
        days6 = [last]
    if cal and extra5 and not days5:
        # legacy count-only rows: keep count without pinning a day
        pass
    return days5, days6


def calendar_stats(year: int, month: int, cal: PayrollMonthCalendar | None = None) -> dict:
    total = month_days(year, month)
    rest5 = count_weekends(year, month, six_day=False)
    rest6 = count_weekends(year, month, six_day=True)
    days5, days6 = _default_extra_days(year, month, cal)
    extra5 = len(days5) if days5 else (cal.extra_rest_5 if cal else (1 if month == 12 and cal is None else 0))
    extra6 = len(days6) if days6 else (cal.extra_rest_6 if cal else (1 if month == 12 and cal is None else 0))
    if days5:
        extra5 = len(days5)
    if days6:
        extra6 = len(days6)
    # TZ Dec 2026 example: 5-day 4 rest + 1 extra → 26 work; 6-day 8+1 → 22.
    if cal is None and month == 12 and not days5 and not days6:
        extra5 = 1
        extra6 = 1
        days5 = [total]
        days6 = [total]
    return {
        'total_days': total,
        'rest_5': rest5,
        'rest_6': rest6,
        'extra_5': extra5,
        'extra_6': extra6,
        'extra_days_5': days5,
        'extra_days_6': days6,
        'work_5': max(0, total - rest5 - extra5),
        'work_6': max(0, total - rest6 - extra6),
    }


def calendar_grid(year: int, month: int, cal: PayrollMonthCalendar | None = None) -> dict:
    """Build a Windows-style month grid (weeks of Mon..Sun)."""
    stats = calendar_stats(year, month, cal)
    extra5 = set(stats['extra_days_5'])
    extra6 = set(stats['extra_days_6'])
    today = date.today()
    first_wd = date(year, month, 1).weekday()  # Mon=0
    total = stats['total_days']
    cells: list[dict | None] = [None] * first_wd
    for day in range(1, total + 1):
        d = date(year, month, day)
        wd = d.weekday()
        cells.append(
            {
                'day': day,
                'weekday': wd,
                'name': WEEKDAY_NAMES_UZ[wd],
                'is_sat': wd == 5,
                'is_sun': wd == 6,
                'is_weekend_5': wd >= 5,
                'is_weekend_6': wd == 6,
                'is_extra_5': day in extra5,
                'is_extra_6': day in extra6,
                'is_extra': day in extra5 or day in extra6,
                'is_today': d == today,
                'is_work_5': wd < 5 and day not in extra5,
                'is_work_6': wd < 6 and day not in extra6,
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


def active_employees(q: str = '', dept_id: int | None = None):
    qs = (
        Employee.objects.filter(status=Employee.STATUS_ACTIVE, workplace__status=Workplace.STATUS_OCCUPIED)
        .select_related('workplace__department')
        .order_by('last_name', 'first_name')
    )
    if dept_id:
        qs = qs.filter(workplace__department_id=dept_id)
    if q:
        qs = qs.filter(
            Q(last_name__icontains=q)
            | Q(first_name__icontains=q)
            | Q(middle_name__icontains=q)
            | Q(pinfl__icontains=q)
        )
    return qs


def ensure_snapshots(year: int, month: int):
    """Create month snapshots from live cards if missing (immutable once created)."""
    stats = calendar_stats(year, month, PayrollMonthCalendar.objects.filter(year=year, month=month).first())
    for emp in active_employees():
        if EmployeeMonthSnapshot.objects.filter(year=year, month=month, employee=emp).exists():
            continue
        wp = emp.workplace
        # Staff-table seats have no numeric oklad yet — seed a reviewable demo amount
        # so payroll tables are not empty zeros until the user edits the month snapshot.
        if wp.salary_amount is not None:
            salary = money(wp.salary_amount)
        elif wp.salary_mode == Workplace.SALARY_STAFF:
            salary = money('5000000')
        else:
            salary = money(0)
        work_days = stats['work_5']
        avg_daily = (salary / Decimal(work_days)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if work_days else Decimal('0')
        EmployeeMonthSnapshot.objects.create(
            year=year,
            month=month,
            employee=emp,
            full_name=emp.full_name,
            position=wp.title_uz,
            department_name=wp.department.name_uz,
            pinfl=emp.pinfl,
            workplace_created=wp.created_at.date() if wp.created_at else emp.hired_at,
            stavka=wp.stavka,
            work_type=EmployeeMonthSnapshot.WORK_TIME,
            week_days=EmployeeMonthSnapshot.WEEK_5,
            salary_amount=salary,
            avg_monthly=salary,
            avg_daily=avg_daily,
            insurance_tenure_months=emp.insurance_tenure_months or 0,
        )


def ensure_payroll_rows(year: int, month: int):
    """Seed demo PayrollRow values for each section so tables are reviewable."""
    ensure_snapshots(year, month)
    stats = calendar_stats(year, month, PayrollMonthCalendar.objects.filter(year=year, month=month).first())
    snaps = list(EmployeeMonthSnapshot.objects.filter(year=year, month=month).select_related('employee'))
    for snap in snaps:
        emp = snap.employee
        salary = money(snap.salary_amount)
        work_days = stats['work_5'] if snap.week_days == '5' else stats['work_6']
        daily = money(snap.avg_daily) or (salary / Decimal(work_days or 1))

        def row(section, values):
            PayrollRow.objects.get_or_create(
                year=year,
                month=month,
                section=section,
                employee=emp,
                defaults={'values': values},
            )

        leave_days = 0
        sick_days = 3 if emp == snaps[0].employee else 0
        unpaid = 0
        actual_days = max(0, work_days - leave_days - sick_days - unpaid)
        oklad = money(salary * Decimal(actual_days) / Decimal(work_days or 1)) if snap.work_type == '1' else salary

        row(
            PayrollRow.SECTION_TABEL,
            {
                'work_type': snap.get_work_type_display(),
                'week_days': snap.get_week_days_display(),
                'month_work_days': work_days,
                'leave_sick_days': leave_days + sick_days,
                'unpaid_days': unpaid,
                'actual_days_or_volume': actual_days,
                'salary': str(salary),
                'calculated_oklad': str(oklad),
            },
        )
        leave_pay = money(0)
        row(
            PayrollRow.SECTION_LEAVE,
            {
                'avg_monthly': str(snap.avg_monthly),
                'avg_daily': str(daily),
                'main_days': 0,
                'privilege_days': 0,
                'privilege_name': '',
                'extra_days': 0,
                'total_days': 0,
                'total_sum': '0',
                'coeff_sum': '0',
            },
        )
        sick_pay = money(daily * sick_days * Decimal('0.60')) if sick_days else Decimal('0')
        row(
            PayrollRow.SECTION_SICK,
            {
                'insurance_months': snap.insurance_tenure_months,
                'avg_monthly': str(snap.avg_monthly),
                'avg_daily': str(daily),
                'sheet_number': 'KV-001' if sick_days else '',
                'start': f'01.{month:02d}.{year}' if sick_days else '',
                'end': f'03.{month:02d}.{year}' if sick_days else '',
                'calendar_days': sick_days,
                'benefit_days': sick_days,
                'privilege': 'Imtiyoz mavjud emas',
                'percent': 60 if sick_days else 0,
                'employer_share': str(sick_pay),
                'state_share': '0',
                'total': str(sick_pay),
            },
        )
        trip_pay = Decimal('0')
        row(
            PayrollRow.SECTION_TRIP,
            {
                'start': '',
                'end': '',
                'days': 0,
                'place': '',
                'purpose': '',
                'per_diem': '0',
                'travel': '0',
                'hotel': '0',
                'other': '0',
                'advance': '0',
                'total_cost': '0',
                'pay_to_emp': '0',
                'emp_returns': '0',
                'order': '',
            },
        )
        bonus = money(salary * Decimal('0.10')) if emp == snaps[0].employee else Decimal('0')
        row(
            PayrollRow.SECTION_BONUS,
            {
                'oklad': str(salary),
                'avg': str(snap.avg_monthly),
                'ustama_base': 'Oklad',
                'mukofot_base': 'O‘rtacha daromad' if emp != snaps[0].employee else 'Oklad',
                # legacy alias kept for older Excel imports
                'base': 'Oklad',
                'ustama_staj_pct': 5,
                'ustama_staj': str(money(salary * Decimal('0.05'))) if bonus else '0',
                'ustama_malaka_pct': 0,
                'ustama_malaka': '0',
                'ustama_iqlim_pct': 0,
                'ustama_iqlim': '0',
                'ustama_zarar_pct': 0,
                'ustama_zarar': '0',
                'ustama_kpi_pct': 0,
                'ustama_kpi': '0',
                'ustama_other_pct': 0,
                'ustama_other': '0',
                'muk_special': '0',
                'muk_year': '0',
                'muk_quarter': str(bonus) if bonus else '0',
                'muk_holiday': '0',
                'muk_creative': '0',
                'muk_high': '0',
                'total': str(bonus + (money(salary * Decimal('0.05')) if bonus else 0)),
            },
        )
        aid = Decimal('1000000') if emp == snaps[0].employee else Decimal('0')
        row(
            PayrollRow.SECTION_AID,
            {
                'salary': str(salary),
                'avg': str(snap.avg_monthly),
                'ytd_aid': str(aid),
                'aid_type': AID_TYPES[8],
                'aid_base': AID_BASES[2],
                'aid_method': AID_METHODS[0],
                'aid_coeff': '',
                'aid_sum': str(aid),
                'tax_free': str(aid),
                'taxable': '0',
                'prev_debt': '500000' if aid else '0',
                'adv_type': '',
                'adv_date': '',
                'adv_given': '0',
                'adv_repaid': '0',
                'adv_left': '0',
            },
        )
        income = oklad + leave_pay + sick_pay + trip_pay + bonus + aid
        tax_rate = Decimal('12')
        tax_amt = money(income * tax_rate / Decimal('100'))
        inps = money(income * Decimal('0.001'))
        row(
            PayrollRow.SECTION_TAX,
            {
                'income': str(income),
                'rate': str(tax_rate),
                'privilege_name': '',
                'privilege_amount': '0',
                'tax': str(tax_amt),
                'social_rate': '12',
                'social': str(money(income * Decimal('0.12'))),
                'inps_mandatory': str(inps),
                'inps_voluntary': '0',
                'total_withhold': str(tax_amt + inps),
            },
        )
        deduct_total = Decimal('1350000') if emp == snaps[0].employee else Decimal('0')
        row(
            PayrollRow.SECTION_DEDUCT,
            {
                'net_before': str(income - tax_amt - inps),
                'items': [
                    {'type': 'Aliment', 'basis': 'Sud 12.01.2025', 'pct': 25, 'sum': '1250000'},
                    {'type': 'Sud/MIB', 'basis': 'MIB-88', 'pct': 0, 'sum': '100000'},
                ]
                if deduct_total
                else [],
                'total': str(deduct_total),
            },
        )
        row(
            PayrollRow.SECTION_JSHDS,
            {
                'workplace_created': snap.workplace_created.strftime('%d.%m.%Y') if snap.workplace_created else '',
                'person_type': snap.person_type_code,
                'status_in_period': snap.status_code,
                'contract_type': snap.contract_type_code,
                'stavka': str(snap.stavka),
                'workplace_type': snap.workplace_type_code,
                'ytd_income': str(income),
                'period_income': str(income),
                'jshds_total': str(tax_amt),
                'jshds_period': str(tax_amt),
                'privileges': [],
            },
        )
        to_pay = money(income - tax_amt - inps - deduct_total)
        row(
            PayrollRow.SECTION_SUMMARY,
            {
                'opening_debt': '0',
                'base_salary': str(oklad),
                'leave_pay': str(leave_pay),
                'sick_pay': str(sick_pay),
                'trip_pay': str(trip_pay),
                'bonus': str(bonus),
                'aid': str(aid),
                'advance': '0',
                'total_income': str(income),
                'jshds_pct': str(tax_rate),
                'jshds': str(tax_amt),
                'inps': str(inps),
                'other_deduct': str(deduct_total),
                'to_pay': str(to_pay),
                'closing_debt': '0',
                'paid': str(to_pay),
            },
        )

    # Archive stubs for years before live window (company start Apr 2022).
    for y in range(2022, live_years()[-1]):
        start_m = 4 if y == 2022 else 1
        for m in range(start_m, 13):
            PayrollArchiveFile.objects.get_or_create(
                year=y,
                month=m,
                defaults={'title': f'Maosh_{y}_{m:02d}.xlsx'},
            )
        PayrollArchiveFile.objects.get_or_create(
            year=y,
            month=None,
            defaults={'title': f'Maosh_{y}.zip'},
        )


def department_tree(departments):
    """Build nested list for personnel UI: [{dept, depth, children...}] flattened."""
    by_parent: dict = {}
    for d in departments:
        by_parent.setdefault(d.parent_id, []).append(d)
    for kids in by_parent.values():
        kids.sort(key=lambda x: (x.sort_order, x.id))

    rows = []

    def walk(parent_id, depth):
        for d in by_parent.get(parent_id, []):
            rows.append({'dept': d, 'depth': depth})
            walk(d.id, depth + 1)

    # Roots: is_none first, then orphans
    roots = [d for d in departments if d.is_none]
    if not roots:
        roots = [d for d in departments if d.parent_id is None]
    for root in roots:
        rows.append({'dept': root, 'depth': 0})
        walk(root.id, 1)
    # Any disconnected nodes
    seen = {r['dept'].id for r in rows}
    for d in departments:
        if d.id not in seen:
            rows.append({'dept': d, 'depth': 0})
    return rows
