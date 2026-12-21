"""Single payroll calculation module (HR5 TZ §2 / §6).

Everything shown on the payroll screens, in Excel exports, the archive and the dashboard is
*derived* here from:  month snapshot (Xodim ma'lumoti) + Kalendar + manual inputs
(``PayrollRow.values``) + the history of earlier months (debts, YTD, 12-month average).

Nothing in this module writes to the database except :func:`ensure_snapshots_range`.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db.models import Q

from .models import (
    Employee,
    EmployeeMonthSnapshot,
    PayrollMonthCalendar,
    PayrollPeriod,
    PayrollRow,
    PayrollSettings,
    Workplace,
)

ZERO = Decimal('0')
CENT = Decimal('0.01')

# ---- reference tables (also used by templates / Excel) ---------------------------------------

AID_TYPES = [
    '1-Xodimning oila a’zosi vafoti munosabati bilan',
    '2-Xodim vafot etganda uning oila a’zolariga',
    '3-Farzand tug‘ilishi munosabati bilan',
    '4-Xodimning nikohi munosabati bilan',
    '5-Xodim yoki farzandini davolash uchun',
    '6-Mehnatda mayib bo‘lish yoki kasb kasalligi munosabati bilan',
    '7-Pensiyaga chiqish munosabati bilan',
    '8-Qishloq xo‘jaligi mahsulotlarini xarid qilish uchun',
    '9-Mehnat ta’tiliga chiqish munosabati bilan',
    '10-Boshqa moddiy yordam',
]
AID_BASES = ['1-Oklad', '2-O‘rtacha daromad', '3-Aniq summa']
AID_METHODS = ['1-foiz', '2-baravar']
ADVANCE_TYPES = [
    '1-Ish haqi avansi',
    '2-Xodimga berilgan qaytariladigan qarz',
    '3-Xo‘jalik xarajatlari uchun berilgan avans',
    '4-Xizmat safari uchun berilgan avans',
    '5-Boshqa qaytariladigan bo‘nak',
]
RETURNABLE_ADVANCE = {2, 3, 5}
BONUS_BASES = ['Oklad', 'O‘rtacha daromad']
SICK_PRIVILEGE_NONE = 'Imtiyoz mavjud emas'
SICK_PRIVILEGES = [SICK_PRIVILEGE_NONE, 'Imtiyozli toifa (100%)']
MANDATORY_DEDUCT_TYPES = ['Aliment', 'Sud qarori', 'MIB ijro varaqasi', 'Moddiy zararni qoplash', 'Boshqa']
APPLICATION_DEDUCT_TYPES = [
    'Kasaba uyushma badali',
    'Qarz / bo‘nak qaytarish',
    'Kredit',
    'Ixtiyoriy sug‘urta',
    'Boshqa',
]

USTAMA_FIELDS = [
    ('u_extra_work', 'Qo‘shimcha yuklatilgan ish uchun'),
    ('u_volume', 'Ish hajmi uchun'),
    ('u_qual', 'Malaka uchun'),
    ('u_climate', 'Noqulay sharoit (iqlim) uchun'),
    ('u_harm', 'Zararli / og‘ir mehnat uchun'),
    ('u_kpi', 'KPI'),
    ('u_other', 'Boshqa'),
]
MUKOFOT_FIELDS = [
    ('m_special', 'Alohida topshiriq uchun'),
    ('m_year', 'Yil yakuni'),
    ('m_quarter', 'Chorak uchun'),
    ('m_holiday', 'Bayram mukofoti uchun'),
    ('m_incentive', 'Moddiy rag‘batlantirish'),
    ('m_achieve', 'Mehnatdagi yutuqlar uchun'),
    ('m_other', 'Boshqa'),
]

MONTH_STATUS_LABELS = {
    'approved': 'Tasdiqlangan',
    'overdue': 'Muddati o‘tgan',
    'pending': 'Tasdiqlash kutilmoqda',
    'future': 'Muddati kelmagan',
}


# ---- small helpers -------------------------------------------------------------------------


def num(value) -> Decimal:
    """Forgiving number parser: '1 365 000,50' -> Decimal('1365000.50'); junk -> 0."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return ZERO
    text = str(value).replace('\xa0', '').replace(' ', '').replace(',', '.').replace('%', '')
    if not text:
        return ZERO
    try:
        return Decimal(text)
    except Exception:
        return ZERO


def q2(value) -> Decimal:
    return num(value).quantize(CENT, rounding=ROUND_HALF_UP)


def is_blank(value) -> bool:
    return value is None or str(value).strip() == ''


def parse_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or '').strip()
    if not text:
        return None
    for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def month_range(year: int, month: int) -> tuple[date, date]:
    first = date(year, month, 1)
    nxt = date(year + (month == 12), (month % 12) + 1, 1)
    return first, nxt - timedelta(days=1)


def iter_months(start: tuple[int, int], end: tuple[int, int]):
    y, m = start
    while (y, m) <= end:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    idx = year * 12 + (month - 1) + delta
    return idx // 12, idx % 12 + 1


def months_between(d1: date, d2: date) -> int:
    return max(0, (d2.year - d1.year) * 12 + d2.month - d1.month)


def _lines(raw) -> list[dict]:
    return [dict(x) for x in (raw or []) if isinstance(x, dict)]


def _nonblank_line(line: dict, keys: tuple[str, ...]) -> bool:
    return any(not is_blank(line.get(k)) and str(line.get(k)).strip() not in ('0', '0.00') for k in keys)


# ---- roster / snapshots ----------------------------------------------------------------------


def roster(year: int, month: int, q: str = '', dept_id: int | None = None):
    """Employees that belong to the month by hire / dismissal dates (HR5 G6)."""
    first, last = month_range(year, month)
    qs = (
        Employee.objects.filter(Q(hired_at__isnull=True) | Q(hired_at__lte=last))
        .filter(Q(status=Employee.STATUS_ACTIVE) | Q(dismissed_at__gte=first))
        .select_related('workplace__department')
        .order_by('last_name', 'first_name', 'id')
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


def _snapshot_defaults(emp: Employee, stats: dict) -> dict:
    wp = emp.workplace
    salary = money_or_zero(wp.salary_amount)
    return dict(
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
        avg_daily=q2(salary / Decimal('25.3')) if salary else ZERO,
        insurance_tenure_months=emp.insurance_tenure_months or 0,
        tabel_number=emp.tabel_number,
    )


def money_or_zero(value) -> Decimal:
    return q2(value) if value is not None else ZERO


def ensure_snapshots(year: int, month: int) -> None:
    """Create the frozen Xodim ma'lumoti rows for the month (never overwrites)."""
    from .payroll import calendar_stats  # local import: payroll.py imports this module

    stats = calendar_stats(year, month, PayrollMonthCalendar.objects.filter(year=year, month=month).first())
    have = set(EmployeeMonthSnapshot.objects.filter(year=year, month=month).values_list('employee_id', flat=True))
    for emp in roster(year, month):
        if emp.id in have:
            continue
        EmployeeMonthSnapshot.objects.create(year=year, month=month, employee=emp, **_snapshot_defaults(emp, stats))


def ensure_snapshots_range(start: tuple[int, int], end: tuple[int, int]) -> None:
    for y, m in iter_months(start, end):
        ensure_snapshots(y, m)


def first_data_month(upto: tuple[int, int], max_back: int = 59) -> tuple[int, int]:
    """Start of the debt / average chain (HR6 F10).

    Balances start at zero in the first month where the user actually entered something
    (a saved input row or an approved period). Months nobody touched before that never
    accumulate phantom debts. With no data at all the chain is just the requested month.
    """
    floor = shift_month(upto[0], upto[1], -max_back)
    found = [upto]
    first_row = PayrollRow.objects.order_by('year', 'month').values_list('year', 'month').first()
    if first_row:
        found.append(tuple(first_row))
    first_period = (
        PayrollPeriod.objects.filter(approved=True).order_by('year', 'month').values_list('year', 'month').first()
    )
    if first_period:
        found.append(tuple(first_period))
    return max(min(found), floor)


chain_start = first_data_month


# ---- settings / month status -------------------------------------------------------------------


def month_status(year: int, month: int, today: date | None = None, approved: set | None = None, st: PayrollSettings | None = None) -> str:
    today = today or date.today()
    if approved is None:
        approved = set(PayrollPeriod.objects.filter(approved=True).values_list('year', 'month'))
    if (year, month) in approved:
        return 'approved'
    cur = (today.year, today.month)
    if (year, month) > cur:
        return 'future'
    if (year, month) == cur:
        return 'pending'
    st = st or PayrollSettings.load()
    _, last = month_range(year, month)
    return 'overdue' if today > last + timedelta(days=st.deadline_days) else 'pending'


def month_statuses(year: int, today: date | None = None) -> dict[int, str]:
    approved = set(PayrollPeriod.objects.filter(approved=True).values_list('year', 'month'))
    st = PayrollSettings.load()
    return {m: month_status(year, m, today, approved, st) for m in range(1, 13)}


def is_locked(year: int, month: int) -> bool:
    return PayrollPeriod.objects.filter(year=year, month=month, approved=True).exists()


# ---- manual input loading --------------------------------------------------------------------


def load_manual(year: int, month: int) -> dict[str, dict[int, dict]]:
    out: dict[str, dict[int, dict]] = {}
    for row in PayrollRow.objects.filter(year=year, month=month):
        out.setdefault(row.section, {})[row.employee_id] = dict(row.values or {})
    return out


# ---- per-employee state across months ---------------------------------------------------------


def _new_state() -> dict:
    return {
        'close_company': ZERO,
        'close_employee': ZERO,
        'adv_debt': ZERO,
        'hist': [],  # gross monthly income, oldest first
        'ytd_year': None,
        'ytd': {},
    }


def _reset_ytd(st: dict, year: int) -> None:
    if st['ytd_year'] != year:
        st['ytd_year'] = year
        st['ytd'] = {'income': ZERO, 'jshds': ZERO, 'aid': ZERO, 'sick_days': ZERO, 'exempt': {}}


def _is_work_day(d: date, six_day: bool, rest_days: set[int]) -> bool:
    """``rest_days`` = every non-working day number of the month (weekly + official + manual)."""
    return d.day not in rest_days


def sick_pct(staj_months: int, privilege: str, cfg: PayrollSettings) -> Decimal:
    if privilege and privilege != SICK_PRIVILEGE_NONE:
        return Decimal('100')
    for limit, pct in cfg.sick_tiers or PayrollSettings.DEFAULT_TIERS:
        if staj_months <= int(limit):
            return Decimal(str(pct))
    return Decimal('100')


# ---- the month calculation ---------------------------------------------------------------------


def _calc_employee(year, month, snap, manual, stats, cal, cfg, state, frozen=False) -> dict:
    emp = snap.employee
    first, last = month_range(year, month)
    st = state
    _reset_ytd(st, year)
    ytd = st['ytd']
    flags: list[dict] = []

    def flag(level: str, text: str, section: str = '') -> None:
        flags.append({'level': level, 'text': text, 'section': section})

    wt = snap.work_type
    six = snap.week_days == EmployeeMonthSnapshot.WEEK_6
    work_days = Decimal(stats['work_6'] if six else stats['work_5'])
    extra_days = set(stats['rest_set_6'] if six else stats['rest_set_5'])
    no_work = bool(cal and cal.no_work)
    salary = q2(snap.salary_amount)
    divisor = cfg.avg_divisor or Decimal('25.3')

    # -- averages (previous up to 12 months of gross income) ------------------------------------
    hist = st['hist'][-12:]
    if hist:
        avg_monthly = q2(sum(hist, ZERO) / Decimal(len(hist)))
    elif wt == EmployeeMonthSnapshot.WORK_TIME:
        avg_monthly = salary
    elif wt == EmployeeMonthSnapshot.WORK_DAY:
        avg_monthly = q2(salary * work_days)
    else:
        avg_monthly = ZERO
    avg_daily = q2(avg_monthly / divisor)
    if frozen and snap.avg_monthly:  # approved month: averages were frozen at approval
        avg_monthly, avg_daily = q2(snap.avg_monthly), q2(snap.avg_daily)

    hired = emp.hired_at
    staj_here = months_between(hired, last) if hired else 0
    staj_total = int(snap.insurance_tenure_months or 0) + staj_here

    info = {
        'tabel_number': snap.tabel_number or emp.tabel_number,
        'avg_monthly': avg_monthly,
        'avg_daily': avg_daily,
        'staj_months': staj_total,
        'staj_prior': int(snap.insurance_tenure_months or 0),
        'work_days': work_days,
        'week_days': snap.week_days,
        'work_type': wt,
    }

    # -- Mehnat ta'tili ---------------------------------------------------------------------------
    m = manual.get('leave', {})
    leave = {
        'main_days': num(m.get('main_days')),
        'priv_days': num(m.get('priv_days')),
        'priv_name': m.get('priv_name', ''),
        'extra_days': num(m.get('extra_days')),
        'coeff_sum': q2(m.get('coeff_sum')),
    }
    leave['total_days'] = leave['main_days'] + leave['priv_days'] + leave['extra_days']
    leave['total_sum'] = q2(leave['total_days'] * avg_daily + leave['coeff_sum'])
    leave['avg_monthly'] = avg_monthly
    leave['avg_daily'] = avg_daily

    # -- VML (sick sheets) -------------------------------------------------------------------------
    sick_lines: list[dict] = []
    sick_employer = sick_state = ZERO
    sick_days_month = ZERO
    vml_work_days = 0
    for raw in _lines(manual.get('sick', {}).get('lines')):
        line = {
            'number': raw.get('number', ''),
            'start': raw.get('start', ''),
            'end': raw.get('end', ''),
            'privilege': raw.get('privilege') or SICK_PRIVILEGE_NONE,
        }
        d1, d2 = parse_date(line['start']), parse_date(line['end'])
        line.update(cal_days=0, benefit_days=0, pct=ZERO, employer=ZERO, state=ZERO, total=ZERO, ok=False)
        if d1 and d2 and d2 >= d1:
            lo, hi = max(d1, first), min(d2, last)
            days_here = (hi - lo).days + 1 if hi >= lo else 0
            staj_at_start = int(snap.insurance_tenure_months or 0) + (months_between(hired, d1) if hired else 0)
            pct = sick_pct(staj_at_start, line['privilege'], cfg)
            emp_days = 0
            e_lo, e_hi = max(d1, first), min(d1 + timedelta(days=cfg.sick_employer_days - 1), last)
            if e_hi >= e_lo:
                emp_days = (e_hi - e_lo).days + 1
            emp_days = min(emp_days, days_here)
            employer = q2(Decimal(emp_days) * avg_daily * pct / 100)
            state_amt = q2(Decimal(days_here - emp_days) * avg_daily * pct / 100)
            for i in range(days_here):
                if _is_work_day(lo + timedelta(days=i), six, extra_days):
                    vml_work_days += 1
            line.update(
                cal_days=days_here,
                benefit_days=days_here,
                sheet_days=(d2 - d1).days + 1,
                pct=pct,
                employer=employer,
                state=state_amt,
                total=employer + state_amt,
                ok=True,
            )
            sick_employer += employer
            sick_state += state_amt
            sick_days_month += days_here
        elif line['number'] or line['start'] or line['end']:
            flag('error', 'VML: kasallik varaqasi sanalari to‘liq emas', 'sick')
        sick_lines.append(line)
    sick_total = sick_employer + sick_state
    sick = {
        'lines': sick_lines,
        'employer': sick_employer,
        'state': sick_state,
        'total': sick_total,
        'days': sick_days_month,
        'ytd_days': ytd['sick_days'] + sick_days_month,
        'avg_monthly': avg_monthly,
        'avg_daily': avg_daily,
        'staj_months': staj_total,
        'work_days': vml_work_days,
    }

    # -- Tabel ---------------------------------------------------------------------------------------
    m = manual.get('tabel', {})
    unpaid = num(m.get('unpaid_days')) if wt == EmployeeMonthSnapshot.WORK_TIME else ZERO
    leave_wd = min(leave['total_days'], work_days)
    if wt == EmployeeMonthSnapshot.WORK_PIECE:
        auto_actual = ZERO
    else:
        auto_actual = max(ZERO, work_days - leave_wd - Decimal(vml_work_days) - unpaid)
    manual_actual = None if is_blank(m.get('actual')) else num(m.get('actual'))
    actual = ZERO if no_work else (manual_actual if manual_actual is not None else auto_actual)
    if wt == EmployeeMonthSnapshot.WORK_TIME:
        oklad = q2(salary / work_days * actual) if work_days else ZERO
    else:
        oklad = q2(salary * actual)
    tabel = {
        'work_type': wt,
        'week_days': snap.week_days,
        'work_days': work_days,
        'leave_vml_days': leave_wd + Decimal(vml_work_days),
        'unpaid_days': unpaid,
        'unpaid_raw': m.get('unpaid_days', ''),
        'auto_actual': auto_actual,
        'actual': actual,
        'actual_overridden': manual_actual is not None,
        'salary': salary,
        'oklad': oklad,
        'no_work': no_work,
    }
    if wt == EmployeeMonthSnapshot.WORK_TIME and not no_work and actual > work_days:
        flag('error', 'Tabel: haqiqatda ishlangan kunlar ish kunlaridan ko‘p', 'tabel')

    # -- Xizmat safari --------------------------------------------------------------------------------
    trip_lines = []
    t_total = t_adv = t_to_emp = t_back = t_perdiem = t_exempt = ZERO
    for raw in _lines(manual.get('trip', {}).get('lines')):
        line = {k: raw.get(k, '') for k in ('start', 'end', 'place', 'purpose', 'per_diem', 'travel', 'hotel', 'other', 'advance', 'order')}
        d1, d2 = parse_date(line['start']), parse_date(line['end'])
        days = (d2 - d1).days + 1 if d1 and d2 and d2 >= d1 else 0
        cost = q2(line['per_diem']) + q2(line['travel']) + q2(line['hotel']) + q2(line['other'])
        adv = q2(line['advance'])
        line.update(days=days, total=cost, to_emp=max(ZERO, cost - adv), back=max(ZERO, adv - cost))
        if (d1 or d2) and not days:
            flag('error', 'Xizmat safari: sanalar noto‘g‘ri', 'trip')
        t_total += cost
        t_adv += adv
        t_to_emp += line['to_emp']
        t_back += line['back']
        t_perdiem += q2(line['per_diem'])
        if cfg.trip_exempt_per_day > 0 and days:
            t_exempt += min(q2(line['per_diem']), q2(cfg.trip_exempt_per_day * days))
        trip_lines.append(line)
    trip = {
        'lines': trip_lines,
        'total': t_total,
        'advance': t_adv,
        'to_emp': t_to_emp,
        'back': t_back,
        'days': sum(l['days'] for l in trip_lines),
        'exempt': t_exempt,
    }

    # -- Ustamalar va mukofotlar ---------------------------------------------------------------------
    m = manual.get('bonus', {})
    ub = m.get('ustama_base') or BONUS_BASES[0]
    mb = m.get('mukofot_base') or BONUS_BASES[0]
    u_inputs = {k: m.get(k, '') for k, _ in USTAMA_FIELDS}
    m_inputs = {k: m.get(k, '') for k, _ in MUKOFOT_FIELDS}
    u_pct = sum((num(v) for v in u_inputs.values()), ZERO)
    m_pct = sum((num(v) for v in m_inputs.values()), ZERO)
    u_base_amt = oklad if ub == BONUS_BASES[0] else avg_monthly
    m_base_amt = oklad if mb == BONUS_BASES[0] else avg_monthly
    ustama = q2(u_base_amt * u_pct / 100)
    mukofot = q2(m_base_amt * m_pct / 100)
    bonus = {
        'oklad': oklad,
        'avg_monthly': avg_monthly,
        'ustama_base': ub,
        'mukofot_base': mb,
        'u': u_inputs,
        'm': m_inputs,
        'u_pct': u_pct,
        'm_pct': m_pct,
        'ustama': ustama,
        'mukofot': mukofot,
        'total': ustama + mukofot,
    }

    # -- Moddiy yordam va bo'naklar -------------------------------------------------------------------
    m = manual.get('aid', {})
    aid_lines = []
    aid_total = aid_exempt = aid_taxable = ZERO
    exempt_unknown = False
    for raw in _lines(m.get('aid_lines')):
        line = {k: raw.get(k, '') for k in ('type', 'base', 'method', 'coeff', 'amount')}
        type_no = _lead_int(line['type'])
        base_no = _lead_int(line['base'])
        coeff = num(line['coeff'])
        if base_no == 3:
            amount = q2(line['amount'])
        else:
            base_amt = oklad if base_no == 1 else avg_monthly if base_no == 2 else ZERO
            method_no = _lead_int(line['method'])
            amount = q2(base_amt * coeff / 100) if method_no == 1 else q2(base_amt * coeff) if method_no == 2 else ZERO
        limit = (cfg.aid_limits or {}).get(str(type_no)) if type_no else None
        if amount and limit is None:
            exempt, unknown = ZERO, True
            exempt_unknown = True
        else:
            exempt, unknown = (min(amount, q2(limit)) if amount else ZERO), False
        line.update(sum=amount, exempt=exempt, taxable=amount - exempt, unknown=unknown, type_no=type_no, base_no=base_no)
        if type_no is None and amount:
            flag('error', 'Moddiy yordam: turi tanlanmagan', 'aid')
        aid_total += amount
        aid_exempt += exempt
        aid_lines.append(line)
    aid_taxable = aid_total - aid_exempt

    adv_lines = []
    adv_given_wage = ZERO
    adv_remaining = st['adv_debt']
    repaid_payroll = ZERO
    for raw in _lines(m.get('adv_lines')):
        line = {k: raw.get(k, '') for k in ('type', 'date', 'given', 'repaid', 'payroll_deduct')}
        type_no = _lead_int(line['type'])
        given, repaid = q2(line['given']), q2(line['repaid'])
        line.update(type_no=type_no, given_n=given, repaid_n=repaid)
        if type_no in RETURNABLE_ADVANCE:
            adv_remaining += given - repaid
            if repaid and str(line.get('payroll_deduct', '')) in ('1', 'on', 'True', 'true'):
                repaid_payroll += repaid
        if type_no == 1:
            adv_given_wage += given
        adv_lines.append(line)
    aid = {
        'lines': aid_lines,
        'adv_lines': adv_lines,
        'total': aid_total,
        'exempt': aid_exempt,
        'taxable': aid_taxable,
        'exempt_unknown': exempt_unknown,
        'ytd': ytd['aid'] + aid_total,
        'adv_prev_debt': st['adv_debt'],
        'adv_remaining': adv_remaining,
        'wage_advance': adv_given_wage,
        'repaid_payroll': repaid_payroll,
        'oklad': oklad,
        'avg_monthly': avg_monthly,
    }

    # -- Jami daromad ------------------------------------------------------------------------------------
    jami = oklad + leave['total_sum'] + sick_total + t_to_emp + bonus['total'] + aid_total
    base_tax = max(ZERO, jami - aid_exempt - t_exempt)

    # -- Soliq hisob-kitoblari ---------------------------------------------------------------------------
    m = manual.get('tax', {})
    jshds_gross_rate = num(m.get('jshds_rate')) if not is_blank(m.get('jshds_rate')) else cfg.jshds_rate
    yait_gross_rate = num(m.get('yait_rate')) if not is_blank(m.get('yait_rate')) else cfg.yait_rate
    inps_rate = num(m.get('inps_rate')) if not is_blank(m.get('inps_rate')) else cfg.inps_rate
    jp_lines = [{'number': l.get('number', ''), 'rate': l.get('rate', '')} for l in _lines(m.get('jshds_priv'))]
    yp_lines = [{'number': l.get('number', ''), 'rate': l.get('rate', '')} for l in _lines(m.get('yait_priv'))]
    j_red = sum((num(l['rate']) for l in jp_lines if not is_blank(l['number'])), ZERO)
    y_red = sum((num(l['rate']) for l in yp_lines if not is_blank(l['number'])), ZERO)
    j_eff = max(ZERO, jshds_gross_rate - j_red)
    y_eff = max(ZERO, yait_gross_rate - y_red)
    jshds = q2(base_tax * j_eff / 100)
    inps = q2(base_tax * inps_rate / 100)  # informational: INSIDE JShDS, never subtracted again
    yait = q2(base_tax * y_eff / 100)
    inps_vol = q2(m.get('inps_voluntary'))
    tax = {
        'base': base_tax,
        'jshds_rate': jshds_gross_rate,
        'jshds_priv': jp_lines,
        'jshds_eff': j_eff,
        'jshds': jshds,
        'yait_rate': yait_gross_rate,
        'yait_priv': yp_lines,
        'yait_eff': y_eff,
        'yait': yait,
        'inps_rate': inps_rate,
        'inps': inps,
        'inps_voluntary': inps_vol,
        'total_withhold': jshds + inps_vol,
        'jshds_rate_raw': m.get('jshds_rate', ''),
        'yait_rate_raw': m.get('yait_rate', ''),
        'inps_rate_raw': m.get('inps_rate', ''),
    }

    # -- Maoshdan ushlanmalar ----------------------------------------------------------------------------
    net_before = jami - jshds - inps_vol
    m = manual.get('deduct', {})

    def _group(key: str) -> tuple[list[dict], Decimal]:
        out, tot = [], ZERO
        for raw in _lines(m.get(key)):
            line = {k: raw.get(k, '') for k in ('type', 'basis', 'pct', 'amount')}
            pct = num(line['pct'])
            amount = q2(net_before * pct / 100) if pct else q2(line['amount'])
            line['sum'] = amount
            tot += amount
            out.append(line)
        return out, tot

    mand_lines, mand_total = _group('mandatory')
    app_lines, app_total = _group('by_app')
    app_total += repaid_payroll
    deduct_total = mand_total + app_total
    cap = q2(net_before * cfg.deduct_cap_pct / 100)
    if deduct_total > net_before and deduct_total > 0:
        flag('error', 'Ushlanmalar jami qo‘lga tegishli daromaddan oshib ketdi', 'deduct')
    elif deduct_total > cap and deduct_total > 0:
        flag('warn', f'Ushlanmalar {cfg.deduct_cap_pct}% chegarasidan oshdi', 'deduct')
    deduct = {
        'net_before': net_before,
        'mandatory': mand_lines,
        'by_app': app_lines,
        'mandatory_total': mand_total,
        'by_app_total': app_total,
        'auto_repay': repaid_payroll,
        'total': deduct_total,
    }
    net = net_before - deduct_total
    if net < 0:
        flag('error', 'Xodim qo‘liga hisoblangan maosh manfiy', 'deduct')

    # -- Maosh jami hisobi ---------------------------------------------------------------------------------
    paid = q2(manual.get('summary', {}).get('paid'))
    paid_total = paid + adv_given_wage
    balance = st['close_company'] - st['close_employee'] + net - paid_total
    summary = {
        'opening_company': st['close_company'],
        'opening_employee': st['close_employee'],
        'tabel': oklad,
        'leave': leave['total_sum'],
        'sick': sick_total,
        'trip': t_to_emp,
        'bonus': bonus['total'],
        'aid': aid_total,
        'advance': adv_given_wage,
        'jami': jami,
        'jshds_rate': j_eff,
        'jshds': jshds,
        'inps': inps,
        'deduct': deduct_total,
        'net': net,
        'paid': paid,
        'paid_total': paid_total,
        'close_company': max(ZERO, balance),
        'close_employee': max(ZERO, -balance),
        'yait_rate': y_eff,
        'yait': yait,
    }

    # -- JShDS forma (YTD = January .. this month of the real monthly numbers) ----------------------------
    privs = []
    ex_ytd = dict(ytd['exempt'])
    period_exempt_total = ZERO
    for l in jp_lines:
        if is_blank(l['number']):
            continue
        rate = num(l['rate'])
        per = q2(base_tax * rate / jshds_gross_rate) if jshds_gross_rate else ZERO
        key = str(l['number']).strip()
        ex_ytd[key] = ex_ytd.get(key, ZERO) + per
        period_exempt_total += per
        privs.append({'number': key, 'ytd': ex_ytd[key], 'period': per})
    jshds_form = {
        'workplace_created': snap.workplace_created,
        'person_type': snap.person_type_code,
        'status_code': snap.status_code,
        'contract_type': snap.contract_type_code,
        'stavka': snap.stavka,
        'workplace_type': snap.workplace_type_code,
        'ytd_income': ytd['income'] + jami,
        'period_income': jami,
        'ytd_tax': ytd['jshds'] + jshds,
        'period_tax': jshds,
        'privileges': privs,
    }

    # advance state for the next month
    st['_pending'] = {
        'jami': jami,
        'jshds': jshds,
        'aid': aid_total,
        'sick_days': sick_days_month,
        'exempt': ex_ytd,
        'adv_debt': adv_remaining,
        'close_company': summary['close_company'],
        'close_employee': summary['close_employee'],
    }

    return {
        'emp_id': emp.id,
        'employee': emp,
        'snap': snap,
        'info': info,
        'leave': leave,
        'sick': sick,
        'tabel': tabel,
        'trip': trip,
        'bonus': bonus,
        'aid': aid,
        'tax': tax,
        'deduct': deduct,
        'summary': summary,
        'jshds': jshds_form,
        'flags': flags,
        'section_flags': {sec: [x for x in flags if x['section'] == sec] for sec in {x['section'] for x in flags}},
        'errors': [f['text'] for f in flags if f['level'] == 'error'],
        'warnings': [f['text'] for f in flags if f['level'] == 'warn'],
    }


def _lead_int(text) -> int | None:
    head = str(text or '').split('-', 1)[0].strip()
    return int(head) if head.isdigit() else None


def _commit_state(state: dict) -> None:
    pend = state.pop('_pending', None)
    if not pend:
        return
    state['hist'].append(pend['jami'])
    ytd = state['ytd']
    ytd['income'] += pend['jami']
    ytd['jshds'] += pend['jshds']
    ytd['aid'] += pend['aid']
    ytd['sick_days'] += pend['sick_days']
    ytd['exempt'] = pend['exempt']
    state['adv_debt'] = pend['adv_debt']
    state['close_company'] = pend['close_company']
    state['close_employee'] = pend['close_employee']


def compute_series(upto_year: int, upto_month: int, *, start: tuple[int, int] | None = None, materialize: bool = True) -> dict[tuple[int, int], dict[int, dict]]:
    """Compute every month from the first data month up to (upto_year, upto_month).

    Returns ``{(year, month): {employee_id: result}}``. Earlier months feed debts, 12-month
    averages and YTD columns of later months, so the whole chain is computed in order.
    """
    from .payroll import calendar_stats  # local import (circular)

    upto = (upto_year, upto_month)
    start = start or first_data_month(upto)
    if materialize:
        ensure_snapshots_range(start, upto)
    cfg = PayrollSettings.load()
    approved = set(PayrollPeriod.objects.filter(approved=True).values_list('year', 'month'))
    states: dict[int, dict] = {}
    series: dict[tuple[int, int], dict[int, dict]] = {}
    for y, m in iter_months(start, upto):
        snaps = list(
            EmployeeMonthSnapshot.objects.filter(year=y, month=m).select_related('employee', 'employee__workplace')
        )
        if not snaps:
            series[(y, m)] = {}
            continue
        cal = PayrollMonthCalendar.objects.filter(year=y, month=m).first()
        stats = calendar_stats(y, m, cal)
        manual_all = load_manual(y, m)
        results: dict[int, dict] = {}
        for snap in snaps:
            manual = {sec: rows.get(snap.employee_id, {}) for sec, rows in manual_all.items()}
            state = states.setdefault(snap.employee_id, _new_state())
            results[snap.employee_id] = _calc_employee(
                y, m, snap, manual, stats, cal, cfg, state, frozen=(y, m) in approved
            )
        for emp_id in results:
            _commit_state(states[emp_id])
        series[(y, m)] = results
    return series


def compute_month(year: int, month: int, employee_ids: list[int] | None = None) -> dict[int, dict]:
    """Results of one month (whole history is evaluated so debts / YTD / averages are right)."""
    ensure_snapshots(year, month)
    res = compute_series(year, month).get((year, month), {})
    if employee_ids is not None:
        keep = set(employee_ids)
        res = {k: v for k, v in res.items() if k in keep}
    return res


def totals(results: dict[int, dict], keys: list[tuple[str, str]]) -> dict[str, Decimal]:
    out = {f'{s}.{k}': ZERO for s, k in keys}
    for r in results.values():
        for s, k in keys:
            out[f'{s}.{k}'] += r[s][k]
    return out


def validate_month(results: dict[int, dict]) -> tuple[list[str], list[str]]:
    errors, warns = [], []
    for r in results.values():
        who = r['snap'].full_name
        errors += [f'{who}: {e}' for e in r['errors']]
        warns += [f'{who}: {w}' for w in r['warnings']]
        if r['aid']['exempt_unknown'] and r['aid']['total']:
            warns.append(f'{who}: moddiy yordamning soliqdan ozod qismi tekshirilmagan')
    return errors, warns
