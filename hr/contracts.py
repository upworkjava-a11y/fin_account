"""Electronic labour contract wizard: step layout, defaults, validation and document text."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from django.conf import settings

from . import contract_texts as T
from .services import parse_date

STEP_KEYS = {
    1: ['parties', 'general', 'emp_duties', 'er_duties', 'schedule', 'pay', 'vacation', 'extra', 'requisites'],
    2: ['parties', 'general', 'emp_duties', 'er_duties', 'schedule_remote', 'pay', 'vacation', 'extra_remote', 'requisites'],
    3: ['parties', 'general_seasonal', 'pay_unit', 'worktime', 'extra_seasonal', 'requisites'],
    4: ['parties', 'general', 'emp_duties', 'er_duties', 'schedule', 'pay_unit', 'vacation', 'extra_micro', 'requisites'],
}

STEP_TITLES = {
    'parties': 'Tomonlar',
    'general': 'Umumiy qoidalar',
    'general_seasonal': 'Umumiy qoidalar',
    'emp_duties': 'Xodimning majburiyatlari',
    'er_duties': 'Ish beruvchining majburiyatlari',
    'schedule': 'Ish rejimi',
    'schedule_remote': 'Ish rejimi',
    'pay': 'Mehnatga haq to‘lash',
    'pay_unit': 'Mehnatga haq to‘lash',
    'vacation': 'Ta’tillar',
    'worktime': 'Ish vaqti',
    'extra': 'Qo‘shimcha shartlar',
    'extra_remote': 'Qo‘shimcha shartlar',
    'extra_seasonal': 'Qo‘shimcha shartlar',
    'extra_micro': 'Qo‘shimcha shartlar',
    'requisites': 'Tomonlar rekvizitlari',
}


_REQ_FIELDS = [
    'ee_fio_req', 'ee_passport', 'ee_address', 'ee_phone', 'ee_pinfl', 'ee_jbpn', 'ee_date', 'ee_extra',
    'er_req_fio', 'er_org', 'er_address', 'er_phone', 'er_tin', 'er_date', 'er_extra',
]
STEP_FIELDS = {
    'parties': ['number', 'region', 'district', 'date', 'org_name', 'er_position', 'er_fio', 'ee_fio'],
    'general': ['department', 'add_word', 'position', 'stavka', 'basis', 'indefinite', 'end_date', 'start_date', 'probation', 'probation_term'],
    'general_seasonal': ['department', 'add_word', 'position', 'stavka', 'basis', 'labor_function', 'seasonal_condition', 'end_date', 'start_date'],
    'emp_duties': ['emp_rights_extra', 'emp_duties_extra'],
    'er_duties': ['er_rights_extra', 'er_duties_extra'],
    'schedule': ['hours_mode', 'shift_type', 'days', 'week_days', 'week_hours'],
    'schedule_remote': ['hours_mode', 'days', 'week_days', 'week_hours'],
    'worktime': ['hours_mode', 'days'],
    'pay': ['pay_method', 'pay_amount', 'pay_percent', 'piece_text', 'allowances'],
    'pay_unit': ['pay_unit', 'pay_amount', 'allowances'],
    'vacation': ['leave_main', 'leave_extra'],
    'extra': ['extra_items'],
    'extra_seasonal': ['extra_items'],
    'extra_remote': ['comm_channel', 'report_channel', 'report_time', 'equipment', 'extra_items'],
    'extra_micro': ['e4'],
    'requisites': _REQ_FIELDS,
}


def step_list(form_type: int):
    keys = STEP_KEYS[form_type]
    return [{'n': i + 1, 'key': k, 'title': STEP_TITLES[k]} for i, k in enumerate(keys)]


def org_profile() -> dict:
    """Company profile for contracts — director comes from Tashkilot ma'lumotlari (ORG_DATA)."""
    base = {
        'name': '"XUMO STOMA SERVIS" XUSUSIY KORXONA',
        'director': 'ATAJANOV MANSUR RAXIMOVICH',
        'address': 'Xorazm viloyati, Urganch tumani, YANGI SHOVOT',
        'phone': '+998 90 648-02-28',
        'tin': '206964516',
    }
    try:
        from organization.views import ORG_DATA

        if ORG_DATA.get('name'):
            base['name'] = ORG_DATA['name']
        if ORG_DATA.get('director'):
            base['director'] = ORG_DATA['director']
        if ORG_DATA.get('stir'):
            base['tin'] = ORG_DATA['stir']
    except Exception:
        pass
    base.update(getattr(settings, 'HR_ORG_PROFILE', {}) or {})
    return base


def _org_place(org: dict):
    """Region / district guessed from the organisation address ("Xorazm viloyati, Urganch tumani, ...")."""
    parts = [p.strip() for p in (org.get('address') or '').split(',')]
    region = next((r for r in T.REGIONS if r in parts), 'Toshkent shahri')
    district = next((p for p in parts if p in T.DISTRICTS.get(region, [])), '')
    return region, district


def time_options():
    return [f'{h:02d}:{m:02d}' for h in range(24) for m in (0, 30)]


def fmt_money(value) -> str:
    try:
        amount = Decimal(str(value).replace(' ', '').replace(',', '.'))
    except (InvalidOperation, ValueError):
        return str(value)
    if amount == amount.to_integral():
        return f'{amount:,.0f}'.replace(',', ' ')
    return f'{amount:,.2f}'.replace(',', ' ')


def _money(value):
    raw = (value or '').replace(' ', '').replace(',', '.').strip()
    if not raw:
        return None
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        return None
    return amount if amount >= 0 else None


def _hm(value):
    try:
        h, m = value.split(':')
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


def day_hours(row) -> str:
    start, end = _hm(row.get('from')), _hm(row.get('to'))
    if start is None or end is None or end <= start:
        return '0'
    total = end - start
    ls, le = _hm(row.get('lunch_from')), _hm(row.get('lunch_to'))
    if ls is not None and le is not None and le > ls:
        total -= le - ls
    hours = Decimal(total) / Decimal(60)
    return f'{hours:.1f}'.rstrip('0').rstrip('.') if hours != hours.to_integral() else f'{hours:.0f}'


def default_days(count=5):
    return [
        {'day': T.WEEKDAYS[i], 'from': '09:00', 'to': '18:00', 'lunch_from': '13:00', 'lunch_to': '14:00'}
        for i in range(count)
    ]


def default_data(form_type: int, workplace, stored: dict, number: str) -> dict:
    org = org_profile()
    org_region, org_district = _org_place(org)
    today = date.today().strftime('%d.%m.%Y')
    fio = ' '.join(
        p for p in [stored.get('last_name'), stored.get('first_name'), stored.get('middle_name')] if p
    ).upper()
    amount = ''
    if workplace.salary_amount:
        amount = f'{workplace.salary_amount:.0f}'
    pay_method = 'tariff' if workplace.salary_mode == workplace.SALARY_STAFF else 'fixed'
    passport = f"{stored.get('passport_series', '')}{stored.get('passport_number', '')}".upper()
    data = {
        'number': number,
        'region': org_region,
        'district': org_district,
        'date': today,
        'org_name': org['name'],
        'er_position': 'директори',
        'er_fio': org['director'],
        'ee_fio': fio,
        'department': workplace.department.name_uz,
        'add_word': form_type == 1,
        'position': workplace.title_uz,
        'stavka': f'{workplace.stavka:.2f}',
        'basis': T.BASIS_MAIN,
        'indefinite': True,
        'end_date': '',
        'start_date': today,
        'probation': False,
        'probation_term': '',
        'labor_function': '',
        'seasonal_condition': '',
        'emp_rights_extra': [],
        'emp_duties_extra': [],
        'er_rights_extra': [],
        'er_duties_extra': [],
        'hours_mode': 'normal',
        'shift_type': 'daily',
        'days': default_days(3 if form_type == 2 else 5),
        'week_days': '3' if form_type == 2 else '5',
        'week_hours': '24' if form_type == 2 else '40',
        'pay_method': pay_method,
        'pay_amount': amount,
        'pay_percent': '',
        'piece_text': '',
        'pay_unit': 'time',
        'allowances': [],
        'leave_main': '21',
        'leave_extra': '9' if form_type == 1 else '1',
        'extra_items': [],
        'comm_channel': '',
        'report_channel': '',
        'report_time': '',
        'equipment': '',
        'e4': {
            'basis_mode': 'law',
            'basis': {},
            'basis_extra': [],
            'duty_mode': 'rules',
            'duty': {},
            'duty_extra': [],
            'notice': T.NOTICE_TERMS[0],
            'notice_other': '',
            'sev_mode': 'no',
            'sev': {},
            'sev_extra': [],
            'comp_mode': 'no',
            'comp': {},
            'comp_extra': [],
        },
        'ee_fio_req': fio,
        'ee_passport': passport,
        'ee_address': stored.get('address', ''),
        'ee_phone': stored.get('phone', ''),
        'ee_pinfl': stored.get('pinfl', ''),
        'ee_jbpn': stored.get('pinfl', ''),
        'ee_date': today,
        'ee_extra': [],
        'er_req_fio': org['director'],
        'er_org': org['name'],
        'er_address': org['address'],
        'er_phone': org['phone'],
        'er_tin': org['tin'],
        'er_date': today,
        'er_extra': [],
    }
    return data


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _s(post, name, default=''):
    return (post.get(name) or default).strip()


def _lst(post, name):
    return [v.strip() for v in post.getlist(name) if v.strip()]


def _pairs(post, key_name, val_name):
    keys = post.getlist(key_name)
    vals = post.getlist(val_name)
    rows = []
    for i, key in enumerate(keys):
        key = key.strip()
        val = (vals[i] if i < len(vals) else '').strip()
        if key or val:
            rows.append({'k': key, 'v': val})
    return rows


def _parse_allowances(post, errors):
    kinds = post.getlist('al_kind')
    customs = post.getlist('al_custom')
    amounts = post.getlist('al_amount')
    rows = []
    for i, kind in enumerate(kinds):
        kind = kind.strip()
        custom = (customs[i] if i < len(customs) else '').strip()
        amount = (amounts[i] if i < len(amounts) else '').strip()
        if not kind and not amount:
            continue
        if not kind:
            errors.append('Ustama/mukofot turini tanlang.')
            continue
        if kind == T.ALLOWANCE_OTHER and not custom:
            errors.append('“Boshqa” ustama nomini kiriting.')
        if _money(amount) is None:
            errors.append('Ustama miqdorini to‘g‘ri kiriting.')
        rows.append({'kind': kind, 'custom': custom, 'amount': amount})
    return rows


def _parse_days(post, errors):
    days = post.getlist('day')
    froms = post.getlist('day_from')
    tos = post.getlist('day_to')
    lfs = post.getlist('lunch_from')
    lts = post.getlist('lunch_to')
    rows = []
    for i, day in enumerate(days):
        row = {
            'day': day,
            'from': froms[i] if i < len(froms) else '',
            'to': tos[i] if i < len(tos) else '',
            'lunch_from': lfs[i] if i < len(lfs) else '',
            'lunch_to': lts[i] if i < len(lts) else '',
        }
        rows.append(row)
        start, end = _hm(row['from']), _hm(row['to'])
        if start is None or end is None or end <= start:
            errors.append(f'{day}: ish tugash vaqti boshlanishidan keyin bo‘lishi kerak.')
            continue
        ls, le = _hm(row['lunch_from']), _hm(row['lunch_to'])
        if ls is not None and le is not None:
            if le < ls or ls < start or le > end:
                errors.append(f'{day}: tushlik tanaffusi ish vaqti ichida bo‘lishi kerak.')
    if not rows:
        errors.append('Kamida bitta ish kunini qo‘shing.')
    return rows


def _check_date(value, label, errors, required=True):
    if not value:
        if required:
            errors.append(f'{label}: Maydon bo‘sh qolishi mumkin emas.')
        return None
    parsed = parse_date(value)
    if not parsed:
        errors.append(f'{label} noto‘g‘ri (kk.oo.yyyy).')
    return parsed


def _parse_checklist(post, prefix, items, errors, require_detail=True):
    result = {}
    for item in items:
        code = item[0]
        detail_label = item[2] if len(item) > 2 else None
        on = post.get(f'{prefix}_on_{code}') == 'on'
        text = _s(post, f'{prefix}_text_{code}')
        if on and detail_label and require_detail and not text:
            errors.append(f'{code}) uchun ma’lumot kiriting.')
        result[code] = {'on': on, 'text': text}
    return result


# ---------------------------------------------------------------------------
# Step handlers: mutate ``d`` and return a list of error strings
# ---------------------------------------------------------------------------

def apply_step(key: str, post, d: dict, form_type: int) -> list[str]:
    errors: list[str] = []

    if key == 'parties':
        old = {k: d.get(k, '') for k in ('ee_fio', 'er_fio', 'org_name')}
        for name in ('number', 'region', 'district', 'org_name', 'er_position', 'er_fio', 'ee_fio'):
            d[name] = _s(post, name)
        # keep the requisites page in sync unless the user already edited it
        for src, dst in (('ee_fio', 'ee_fio_req'), ('er_fio', 'er_req_fio'), ('org_name', 'er_org')):
            if not d.get(dst) or d.get(dst) == old[src]:
                d[dst] = d[src]
        d['date'] = _s(post, 'date')
        for name, label in (
            ('number', 'Shartnoma raqami'),
            ('region', 'Shartnoma tuzilgan joy'),
            ('org_name', 'Tashkilot nomi'),
            ('er_position', 'Ish beruvchi rahbarining lavozimi'),
            ('er_fio', 'Ish beruvchi rahbarining F.I.Sh.'),
            ('ee_fio', 'Xodimning F.I.Sh.'),
        ):
            if not d[name]:
                errors.append(f'{label}: Maydon bo‘sh qolishi mumkin emas.')
        _check_date(d['date'], 'Shartnoma tuzilgan sana', errors)

    elif key in ('general', 'general_seasonal'):
        # department, position and stavka stay on the seat; posted copies are ignored.
        d['start_date'] = _s(post, 'start_date')
        d['add_word'] = post.get('add_word') == 'on'
        d['basis'] = _s(post, 'basis')
        if not d['department']:
            errors.append('Bo‘limni kiriting.')
        if not d['position']:
            errors.append('Lavozimni kiriting.')
        stavka = _money(d['stavka'])
        if stavka is None or stavka <= 0 or stavka > Decimal('1.5'):
            errors.append('Stavka noto‘g‘ri.')
        allowed = [T.BASIS_MAIN, T.BASIS_EXTERNAL] if key == 'general_seasonal' else T.BASIS_ALL
        if d['basis'] not in allowed:
            errors.append('Bandlik turini tanlang.')
        start = _check_date(d['start_date'], 'Ish boshlanish sanasi', errors)
        d['end_date'] = _s(post, 'end_date')
        if key == 'general_seasonal':
            d['indefinite'] = False
            d['labor_function'] = _s(post, 'labor_function')
            d['seasonal_condition'] = _s(post, 'seasonal_condition')
            if not d['labor_function']:
                errors.append('Mehnat vazifasini kiriting.')
            if not d['seasonal_condition']:
                errors.append('Ishning mavsumiy xususiyati shartini kiriting.')
            end = _check_date(d['end_date'], 'Shartnoma muddati (gacha)', errors)
            if start and end and end < start:
                errors.append('Shartnoma tugash sanasi boshlanish sanasidan oldin bo‘la olmaydi.')
        else:
            d['indefinite'] = _s(post, 'term') != 'fixed'
            if d['indefinite']:
                d['end_date'] = ''
            else:
                end = _check_date(d['end_date'], 'Shartnoma tugash sanasi', errors)
                if start and end and end < start:
                    errors.append('Shartnoma tugash sanasi boshlanish sanasidan oldin bo‘la olmaydi.')
            d['probation'] = _s(post, 'probation') == 'yes'
            d['probation_term'] = _s(post, 'probation_term')
            if d['probation'] and not d['probation_term']:
                errors.append('Sinov muddatini kiriting.')
            if not d['probation']:
                d['probation_term'] = ''

    elif key == 'emp_duties':
        d['emp_rights_extra'] = _lst(post, 'rights_extra')
        d['emp_duties_extra'] = _lst(post, 'duties_extra')

    elif key == 'er_duties':
        d['er_rights_extra'] = _lst(post, 'rights_extra')
        d['er_duties_extra'] = _lst(post, 'duties_extra')

    elif key in ('schedule', 'schedule_remote', 'worktime'):
        d['hours_mode'] = _s(post, 'hours_mode', 'normal')
        if d['hours_mode'] not in dict(T.HOURS_MODES):
            errors.append('Ish kuni rejimini tanlang.')
        if key == 'worktime':
            row = {
                'day': '',
                'from': _s(post, 'day_from'),
                'to': _s(post, 'day_to'),
                'lunch_from': _s(post, 'lunch_from'),
                'lunch_to': _s(post, 'lunch_to'),
            }
            start, end = _hm(row['from']), _hm(row['to'])
            if start is None or end is None or end <= start:
                errors.append('Ish tugash vaqti boshlanishidan keyin bo‘lishi kerak.')
            d['days'] = [row]
        else:
            if key == 'schedule':
                d['shift_type'] = _s(post, 'shift_type', 'daily')
            d['days'] = _parse_days(post, errors)
            d['week_days'] = _s(post, 'week_days')
            d['week_hours'] = _s(post, 'week_hours')
            if not d['week_days'].isdigit() or not 1 <= int(d['week_days']) <= 7:
                errors.append('Ish haftasi kunlari soni 1 dan 7 gacha bo‘lishi kerak.')
            hours = _money(d['week_hours'])
            if hours is None or hours <= 0 or hours > 168:
                errors.append('Haftalik soatlarni to‘g‘ri kiriting.')

    elif key == 'pay':
        d['pay_method'] = _s(post, 'pay_method')
        d['pay_amount'] = _s(post, 'pay_amount')
        d['pay_percent'] = _s(post, 'pay_percent')
        d['piece_text'] = _s(post, 'piece_text')
        allowed = dict(T.PAY_METHODS)
        if form_type == 2:
            allowed.pop('piece')
        if d['pay_method'] not in allowed:
            errors.append('Mehnatga haq to‘lash usulini tanlang.')
        elif d['pay_method'] == 'fixed' and (_money(d['pay_amount']) or Decimal(0)) <= 0:
            errors.append('Summani kiriting.')
        elif d['pay_method'] == 'percent' and (_money(d['pay_percent']) or Decimal(0)) <= 0:
            errors.append('Foiz miqdorini kiriting.')
        elif d['pay_method'] == 'piece' and not d['piece_text']:
            errors.append('Ishbay to‘lov tartibini kiriting (maydon bo‘sh qolishi mumkin emas).')
        d['allowances'] = _parse_allowances(post, errors)

    elif key == 'pay_unit':
        d['pay_unit'] = _s(post, 'pay_unit')
        d['pay_amount'] = _s(post, 'pay_amount')
        if d['pay_unit'] not in {u for u, _ in T.PAY_UNITS_MICRO}:
            errors.append('Ish haqi turini tanlang.')
        if (_money(d['pay_amount']) or Decimal(0)) <= 0:
            errors.append('Tarif stavkasi (maosh) summasini kiriting.')
        d['allowances'] = _parse_allowances(post, errors)

    elif key == 'vacation':
        d['leave_main'] = _s(post, 'leave_main')
        d['leave_extra'] = _s(post, 'leave_extra')
        if not d['leave_main'].isdigit():
            errors.append('Asosiy ta’til kunlarini kiriting.')
        if not d['leave_extra'].isdigit():
            errors.append('Qo‘shimcha ta’til kunlarini kiriting (0 bo‘lishi mumkin).')

    elif key in ('extra', 'extra_seasonal'):
        d['extra_items'] = _lst(post, 'extra_items')

    elif key == 'extra_remote':
        d['comm_channel'] = _s(post, 'comm_channel')
        d['report_channel'] = _s(post, 'report_channel')
        d['report_time'] = _s(post, 'report_time')
        d['equipment'] = _s(post, 'equipment')
        d['extra_items'] = _lst(post, 'extra_items')
        if not d['comm_channel']:
            errors.append('14-band: aloqa kanalini kiriting.')
        if not d['report_channel']:
            errors.append('15-band: hisobot kanalini kiriting.')
        if not d['report_time']:
            errors.append('15-band: kun, hafta yoki oyning sanasi / aniq vaqtini kiriting.')
        if not d['equipment']:
            errors.append('16-band: asbob-uskunalar ro‘yxatini kiriting.')

    elif key == 'extra_micro':
        e4 = d.setdefault('e4', {})
        e4['basis_mode'] = _s(post, 'basis_mode', 'law')
        e4['basis'] = (
            _parse_checklist(post, 'b13', T.E4_BASIS, errors) if e4['basis_mode'] == 'custom' else {}
        )
        e4['basis_extra'] = _lst(post, 'b13_extra')
        e4['duty_mode'] = _s(post, 'duty_mode', 'rules')
        e4['duty'] = (
            _parse_checklist(post, 'b14', T.E4_DUTIES, errors) if e4['duty_mode'] == 'custom' else {}
        )
        e4['duty_extra'] = _lst(post, 'b14_extra')
        e4['notice'] = _s(post, 'notice', T.NOTICE_TERMS[0])
        e4['notice_other'] = _s(post, 'notice_other')
        if e4['notice'] == 'бошқа' and not e4['notice_other']:
            errors.append('15-band: boshqa muddatni kiriting.')
        e4['sev_mode'] = _s(post, 'sev_mode', 'no')
        e4['sev'] = (
            _parse_checklist(post, 'b16', [(c, t, 'miqdori') for c, t in T.E4_SEVERANCE], errors)
            if e4['sev_mode'] == 'yes'
            else {}
        )
        e4['sev_extra'] = _lst(post, 'b16_extra')
        e4['comp_mode'] = _s(post, 'comp_mode', 'no')
        e4['comp'] = (
            _parse_checklist(post, 'b17', [(c, t, 'miqdori') for c, t in T.E4_COMPENSATION], errors)
            if e4['comp_mode'] == 'yes'
            else {}
        )
        e4['comp_extra'] = _lst(post, 'b17_extra')
        if e4['sev_mode'] == 'yes' and not any(v['on'] for v in e4['sev'].values()) and not e4['sev_extra']:
            errors.append('16-band: kamida bitta to‘lov holatini tanlang.')
        if e4['comp_mode'] == 'yes' and not any(v['on'] for v in e4['comp'].values()) and not e4['comp_extra']:
            errors.append('17-band: kamida bitta to‘lov holatini tanlang.')

    elif key == 'requisites':
        for name in (
            'ee_fio_req', 'ee_passport', 'ee_address', 'ee_phone', 'ee_pinfl', 'ee_jbpn', 'ee_date',
            'er_req_fio', 'er_org', 'er_address', 'er_phone', 'er_tin', 'er_date',
        ):
            d[name] = _s(post, name)
        d['ee_extra'] = _pairs(post, 'ee_x_key', 'ee_x_val')
        d['er_extra'] = _pairs(post, 'er_x_key', 'er_x_val')
        for name, label in (
            ('ee_fio_req', 'Xodim F.I.Sh.'),
            ('ee_passport', 'Xodim pasporti'),
            ('er_req_fio', 'Ish beruvchi F.I.Sh.'),
            ('er_org', 'Tashkilot nomi'),
            ('er_tin', 'STIR'),
        ):
            if not d[name]:
                errors.append(f'{label}: Maydon bo‘sh qolishi mumkin emas.')
        d['ee_fio'] = d['ee_fio_req'] or d.get('ee_fio', '')
    return errors


# ---------------------------------------------------------------------------
# Document text
# ---------------------------------------------------------------------------

def _term_text(d):
    start = d.get('start_date', '')
    if d.get('indefinite'):
        return f'Шартнома муддати {start} дан номуайян муддатга.'
    return f'Шартнома муддати {start} дан {d.get("end_date", "")} гача.'


def _hours_label(d):
    return dict(T.HOURS_MODES).get(d.get('hours_mode'), '')


def _schedule_lines(d):
    lines = []
    for row in d.get('days', []):
        t = f"{row.get('from')}–{row.get('to')}"
        lunch = ''
        if row.get('lunch_from') and row.get('lunch_to'):
            lunch = f", тушлик танаффуси {row['lunch_from']}–{row['lunch_to']}"
        prefix = f"{row['day']}: " if row.get('day') else ''
        lines.append(f'{prefix}иш вақти {t}{lunch} ({day_hours(row)} соат)')
    return lines


def _pay_lines(d, form_type):
    lines = []
    if form_type in (1, 2):
        method = d.get('pay_method')
        if method == 'fixed':
            lines.append(f'Ходимга ойлик иш ҳақи аниқ суммада {fmt_money(d.get("pay_amount"))} сўм миқдорида белгиланади.')
        elif method == 'percent':
            lines.append(f'Ходимга иш ҳақи тушумдан олинган {d.get("pay_percent")} фоиз миқдорида белгиланади.')
        elif method == 'tariff':
            lines.append('Ходимга иш ҳақи ягона тариф сеткаси бўйича белгиланади.')
        elif method == 'piece':
            lines.append(f'Ходимга иш ҳақи ишбай (чиқарилган маҳсулот ёки хизматлар учун) тартибда тўланади: {d.get("piece_text")}')
    else:
        unit = dict(T.PAY_UNITS_MICRO).get(d.get('pay_unit'), '')
        lines.append(
            f'Меҳнатга ҳақ тўлаш — {unit}. Ходим тариф ставкаси (лавозим маоши): {fmt_money(d.get("pay_amount"))} сўм.'
        )
    for row in d.get('allowances', []):
        name = row['custom'] if row['kind'] == T.ALLOWANCE_OTHER else row['kind'].split(' — ')[0]
        lines.append(f'{name}: {fmt_money(row["amount"])} сўм.')
    return lines


def _numbered(prefix, items):
    return [{'t': 'li', 'x': f'{prefix}.{i}. {text}'} for i, text in enumerate(items, 1)]


def _requisites(d):
    ee = [
        ('Ф.И.Ш.', d.get('ee_fio_req') or d.get('ee_fio')),
        ('Паспорт', d.get('ee_passport')),
        ('Манзил', d.get('ee_address')),
        ('Телефон рақами', d.get('ee_phone')),
        ('ЖШШИР', d.get('ee_pinfl')),
        ('ЖБПН', d.get('ee_jbpn')),
        ('Сана', d.get('ee_date')),
    ] + [(r['k'], r['v']) for r in d.get('ee_extra', [])]
    er = [
        ('Ф.И.Ш.', d.get('er_req_fio')),
        ('Ташкилот номи', d.get('er_org')),
        ('Жойлашган жойи', d.get('er_address')),
        ('Телефон рақами', d.get('er_phone')),
        ('СТИР', d.get('er_tin')),
        ('Сана', d.get('er_date')),
    ] + [(r['k'], r['v']) for r in d.get('er_extra', [])]
    return ee, er


def _e4_extra_lines(d):
    e4 = d.get('e4', {})
    lines = []
    if e4.get('basis_mode') == 'custom':
        lines.append({'t': 'p', 'x': '13. Меҳнат кодексида назарда тутилган асосдан ташқари, иш берувчи қуйидаги асосларга кўра шартномани бекор қилишга ҳақлидир:'})
        for code, text, detail in T.E4_BASIS:
            item = e4.get('basis', {}).get(code, {})
            if item.get('on'):
                extra = f' ({item["text"]})' if item.get('text') else ''
                lines.append({'t': 'li', 'x': f'{code}) {text}{extra}'})
        for i, text in enumerate(e4.get('basis_extra', []), 8):
            lines.append({'t': 'li', 'x': f'13.{i}) {text}'})
    else:
        lines.append({'t': 'p', 'x': '13. Меҳнат кодексида назарда тутилган асосларга мувофиқ шартномани бекор қилиш.'})
    if e4.get('duty_mode') == 'custom':
        lines.append({'t': 'p', 'x': '14. Ходим қуйидаги меҳнат мажбуриятларни бир марта қўпол равишда бузганда, иш берувчи ўз хоҳишига кўра шартномани бекор қилиши мумкин:'})
        for code, text, detail in T.E4_DUTIES:
            item = e4.get('duty', {}).get(code, {})
            if item.get('on'):
                extra = f' [{item["text"]}]' if item.get('text') else ''
                lines.append({'t': 'li', 'x': f'{code}) {text}{extra}'})
        for i, text in enumerate(e4.get('duty_extra', []), 9):
            lines.append({'t': 'li', 'x': f'14.{i}) {text}'})
    else:
        lines.append({'t': 'p', 'x': '14. Ходим меҳнат мажбуриятларини бузганда ички меҳнат тартиби қоидаларига мувофиқ иш юритилади.'})
    notice = e4.get('notice')
    if notice == 'бошқа':
        notice = e4.get('notice_other')
    lines.append({'t': 'p', 'x': f'15. Иш берувчи томонидан ходимни меҳнат шартномасини бекор қилиш тўғрисида огоҳлантириш муддати: {notice}.'})
    if e4.get('sev_mode') == 'yes':
        lines.append({'t': 'p', 'x': '16. Меҳнат шартномаси бекор қилинганда ходимга тўланадиган ишдан бўшатиш нафақасини тўлаш ҳолати ва миқдорлари:'})
        for code, text in T.E4_SEVERANCE:
            item = e4.get('sev', {}).get(code, {})
            if item.get('on'):
                lines.append({'t': 'li', 'x': f'{code}) {text} — {fmt_money(item["text"])} сўм'})
        for i, text in enumerate(e4.get('sev_extra', []), 13):
            lines.append({'t': 'li', 'x': f'16.{i}) {text}'})
    else:
        lines.append({'t': 'p', 'x': '16. Меҳнат шартномаси бекор қилинганда ходимга ишдан бўшатиш нафақаси тўланмайди.'})
    if e4.get('comp_mode') == 'yes':
        lines.append({'t': 'p', 'x': '17. Меҳнат шартномаси бекор қилинганда ходимга тўланадиган компенсация тўловларини тўлаш ҳолати ва миқдорлари:'})
        for code, text in T.E4_COMPENSATION:
            item = e4.get('comp', {}).get(code, {})
            if item.get('on'):
                lines.append({'t': 'li', 'x': f'{code}) {text} — {fmt_money(item["text"])} сўм'})
        for i, text in enumerate(e4.get('comp_extra', []), 3):
            lines.append({'t': 'li', 'x': f'17.{i}) {text}'})
    else:
        lines.append({'t': 'p', 'x': '17. Меҳнат шартномаси бекор қилинганда ходимга компенсация тўловлари тўланмайди.'})
    lines.append({'t': 'p', 'x': f'18. {T.EXTRA_E4_18}'})
    return lines


def build_contract_blocks(form_type: int, d: dict) -> list[dict]:
    dept = d.get('department', '')
    if d.get('add_word'):
        dept = f'{dept} бўлими'
    blocks: list[dict] = [
        {'t': 'title', 'x': f"{d.get('number')}-сон меҳнат шартномаси"},
        {'t': 'meta', 'l': d.get('region', '') + (f", {d['district']}" if d.get('district') else ''), 'r': f"{d.get('date', '')} й."},
        {
            't': 'p',
            'x': (
                f"1. {d.get('org_name')} нинг {d.get('er_position')} {d.get('er_fio')} номидан, кейинги ўринларда "
                f"«Иш берувчи» деб аталади ва фуқаро (Ўзбекистон Республикаси фуқароси бўлмаган шахс ҳам бўлиши мумкин) "
                f"{d.get('ee_fio')} кейинги ўринларда «Ходим» деб аталади, мазкур шартномани қуйидагилар ҳақида тузди:"
            ),
        },
        {
            't': 'p',
            'x': f"2. Ходим {dept} га {d.get('position')} лавозими/касби бўйича {d.get('stavka')} ставкада ишга қабул қилинади.",
        },
        {'t': 'p', 'x': f"3. Шартнома {d.get('basis')} тузилган ҳисобланади."},
    ]

    if form_type == 3:
        blocks += [
            {'t': 'p', 'x': f"4. Меҳнат вазифаси: {d.get('labor_function')}."},
            {'t': 'p', 'x': f"5. Ишнинг мавсумий хусусиятининг шарти: {d.get('seasonal_condition')}."},
            {'t': 'p', 'x': f"6. Шартнома муддати {d.get('end_date')} гача."},
            {'t': 'p', 'x': f"7. Шартнома бўйича ишлаш {d.get('start_date')} дан бошланади."},
            {'t': 'h', 'x': '8. Меҳнатга ҳақ тўлаш'},
        ]
        unit = dict(T.PAY_UNITS_SEASONAL).get(d.get('pay_unit'), '')
        blocks.append({'t': 'li', 'x': f"Ҳақ тўлаш тури: {unit}. Ходим тариф ставкаси (лавозим маоши): {fmt_money(d.get('pay_amount'))} сўм."})
        for row in d.get('allowances', []):
            name = row['custom'] if row['kind'] == T.ALLOWANCE_OTHER else row['kind'].split(' — ')[0]
            blocks.append({'t': 'li', 'x': f'{name}: {fmt_money(row["amount"])} сўм.'})
        blocks.append({'t': 'h', 'x': f"9. Иш вақти — {_hours_label(d)}"})
        row = (d.get('days') or [{}])[0]
        blocks.append({'t': 'li', 'x': f"Вақт ва тартиб: {row.get('from')}–{row.get('to')}; тушлик танаффуси {row.get('lunch_from')}–{row.get('lunch_to')}."})
        for i, text in enumerate(EXTRA_E3_ITEMS(d), 10):
            blocks.append({'t': 'p', 'x': f'{i}. {text}'})
    else:
        blocks.append({'t': 'p', 'x': f"4. {_term_text(d)}"})
        blocks.append({'t': 'p', 'x': f"5. Шартнома бўйича ишлаш {d.get('start_date')} дан бошланади."})
        if d.get('probation'):
            blocks.append({'t': 'p', 'x': f"6. Дастлабки синов муддати: {d.get('probation_term')}."})
        else:
            blocks.append({'t': 'p', 'x': '6. Дастлабки синов белгиланмаган.'})

        blocks.append({'t': 'h', 'x': '7. Ходимнинг ҳуқуқ ва мажбуриятлари'})
        blocks.append({'t': 'p', 'x': '7.1. Ҳуқуқлар:'})
        blocks += _numbered('7.1', T.EMPLOYEE_RIGHTS + d.get('emp_rights_extra', []))
        blocks.append({'t': 'p', 'x': '7.2. Мажбуриятлар:'})
        blocks += _numbered('7.2', T.EMPLOYEE_DUTIES + d.get('emp_duties_extra', []))

        er_duties = T.EMPLOYER_DUTIES_MICRO if form_type == 4 else T.EMPLOYER_DUTIES_FULL
        blocks.append({'t': 'h', 'x': '8. Иш берувчининг ҳуқуқ ва мажбуриятлари'})
        blocks.append({'t': 'p', 'x': '8.1. Ҳуқуқлар:'})
        blocks += _numbered('8.1', T.EMPLOYER_RIGHTS + d.get('er_rights_extra', []))
        blocks.append({'t': 'p', 'x': '8.2. Мажбуриятлар:'})
        blocks += _numbered('8.2', er_duties + d.get('er_duties_extra', []))

        if form_type == 2:
            blocks.append({'t': 'h', 'x': '9. Масофадан туриб ишлаш жадвали'})
        else:
            blocks.append({'t': 'h', 'x': f"9. Иш куни режими — {dict(T.SHIFT_TYPES).get(d.get('shift_type'), '')}"})
        for line in _schedule_lines(d):
            blocks.append({'t': 'li', 'x': line})
        blocks.append({
            't': 'p',
            'x': f"10. Иш куни режими: {_hours_label(d)}. Иш ҳафтаси {d.get('week_days')} кунлик, иш вақтининг давомийлиги ҳафтасига {d.get('week_hours')} соат.",
        })
        blocks.append({'t': 'h', 'x': '11. Меҳнатга ҳақ тўлаш'})
        for line in _pay_lines(d, form_type):
            blocks.append({'t': 'li', 'x': line})
        blocks.append({
            't': 'p',
            'x': f"12. Ходимга {d.get('leave_main')} кун асосий таътил ва {d.get('leave_extra')} кун қўшимча таътил берилади.",
        })
        if form_type == 1:
            for i, text in enumerate(T.EXTRA_FIXED_E1 + d.get('extra_items', []), 13):
                blocks.append({'t': 'p', 'x': f'{i}. {text}'})
        elif form_type == 2:
            blocks += [
                {'t': 'p', 'x': f'13. {T.EXTRA_E2_13}'},
                {'t': 'p', 'x': f"14. Иш берувчи (ёки унинг масъул вакили) ходимга ахборот-телекоммуникация тармоқлари, шу жумладан Интернет жаҳон ахборот тармоғидан орқали {d.get('comm_channel')} вазифаларни (топшириқларни) юборади."},
                {'t': 'p', 'x': f"15. Ходим меҳнат вазифалари (топшириқлари)ни бажарилганлиги тўғрисидаги маълумотларни {d.get('report_channel')} орқали иш берувчига (ёки унинг масъул вакилига) {d.get('report_time')} тақдим этади."},
                {'t': 'p', 'x': f"16. Меҳнат шартномаси кучга кирганидан сўнг иш берувчи томонидан ходимга меҳнат вазифаларини бажариши учун керак бўладиган қуйидаги асбоб-ускуналар ва (ёки) ташкилий техника билан таъминланади: {d.get('equipment')}"},
            ]
            for i, text in enumerate(T.EXTRA_E2_FIXED_TAIL + d.get('extra_items', []), 17):
                blocks.append({'t': 'p', 'x': f'{i}. {text}'})
        else:
            blocks += _e4_extra_lines(d)

    ee, er = _requisites(d)
    blocks.append({'t': 'h', 'x': 'Меҳнат шартномасининг реквизитлари'})
    blocks.append({'t': 'req', 'ee': ee, 'er': er})
    return blocks


def EXTRA_E3_ITEMS(d):
    return T.EXTRA_FIXED_E3 + d.get('extra_items', [])


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

def _fmt_money_lat(value):
    return fmt_money(value) if value not in (None, '') else '—'


def build_hire_order_blocks(*, org, number, order_date, city, employee, workplace, contract_number, contract_date, start_date, stavka, salary_text, basis):
    director = org['director']
    return [
        {'t': 'meta', 'l': org['name'], 'r': f'STIR: {org.get("tin", "")}'},
        {'t': 'title', 'x': f'BUYRUQ № {number}'},
        {'t': 'meta', 'l': city, 'r': f'{order_date}'},
        {'t': 'h', 'x': 'Ishga qabul qilish to‘g‘risida'},
        {'t': 'p', 'x': f'Asos: mehnat shartnomasi № {contract_number}, {contract_date}.'},
        {'t': 'p', 'x': f'F.I.Sh.: {employee.full_name}'},
        {'t': 'p', 'x': f'JShShIR: {employee.pinfl or "—"}'},
        {'t': 'p', 'x': f'Bo‘lim: {workplace.department.name_uz}'},
        {'t': 'p', 'x': f'Lavozim: {workplace.title_uz}'},
        {'t': 'p', 'x': f'Stavka: {stavka}'},
        {'t': 'p', 'x': f'Oklad / tarif: {salary_text}'},
        {'t': 'p', 'x': f'Ish boshlanish sanasi: {start_date}'},
        {'t': 'p', 'x': f'{employee.full_name} {start_date} sanadan boshlab ishga qabul qilinsin.'},
        {'t': 'p', 'x': f'Asos hujjat: {basis}.'},
        {'t': 'sign', 'x': f'Rahbar: {director}'},
        {'t': 'sign', 'x': 'Buyruq bilan tanishdim: ____________________ (xodim imzosi, sana)'},
    ]


def build_dismiss_order_blocks(*, org, number, order_date, city, employee, workplace, dismissed_at, reason):
    director = org['director']
    return [
        {'t': 'meta', 'l': org['name'], 'r': f'STIR: {org.get("tin", "")}'},
        {'t': 'title', 'x': f'BUYRUQ № {number}'},
        {'t': 'meta', 'l': city, 'r': f'{order_date}'},
        {'t': 'h', 'x': 'Mehnat shartnomasini bekor qilish (ishdan bo‘shatish) to‘g‘risida'},
        {'t': 'p', 'x': f'Asos: {reason}.'},
        {'t': 'p', 'x': f'F.I.Sh.: {employee.full_name}'},
        {'t': 'p', 'x': f'JShShIR: {employee.pinfl or "—"}'},
        {'t': 'p', 'x': f'Bo‘lim: {workplace.department.name_uz}'},
        {'t': 'p', 'x': f'Lavozim: {workplace.title_uz}'},
        {'t': 'p', 'x': f'Stavka: {workplace.stavka:.2f}'},
        {'t': 'p', 'x': f'Oxirgi ish kuni: {dismissed_at}'},
        {'t': 'p', 'x': f'Asos (modda): {reason}'},
        {
            't': 'p',
            'x': (
                f'{employee.full_name} bilan tuzilgan mehnat shartnomasi '
                f'{dismissed_at} sanadan boshlab bekor qilinsin.'
            ),
        },
        {'t': 'sign', 'x': f'Rahbar: {director}'},
        {'t': 'sign', 'x': 'Buyruq bilan tanishdim: ____________________ (xodim imzosi, sana)'},
    ]


def contract_summary_blocks(*, org, contract, employee, workplace):
    """Short record for paper contracts so they appear in the documents tab."""
    return [
        {'t': 'title', 'x': f'Mehnat shartnomasi № {contract.contract_number} (qog‘oz shakli)'},
        {'t': 'p', 'x': f'Ish beruvchi: {org["name"]}'},
        {'t': 'p', 'x': f'Xodim: {employee.full_name}, JShShIR: {employee.pinfl or "—"}'},
        {'t': 'p', 'x': f'Bo‘lim / lavozim: {workplace.department.name_uz} / {workplace.title_uz}'},
        {'t': 'p', 'x': f'Shartnoma sanasi: {contract.contract_date.strftime("%d.%m.%Y") if contract.contract_date else "—"}'},
        {
            't': 'p',
            'x': 'Muddati: muddatsiz'
            if contract.indefinite
            else f'Muddati: {contract.end_date.strftime("%d.%m.%Y") if contract.end_date else "—"} gacha',
        },
        {'t': 'p', 'x': f'Ish boshlangan sana: {contract.start_date.strftime("%d.%m.%Y") if contract.start_date else "—"}'},
        {'t': 'p', 'x': f'Stavka: {contract.stavka}'},
    ]
