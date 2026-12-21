"""Excel export / template / import for the payroll screens (HR5 TZ §4.1).

* Maosh jami hisobi  -> one workbook, one sheet per section + hidden ``meta`` sheet.
* Every other section -> a single-sheet workbook that touches only that section.

Import matches rows by JShShIR, validates every cell and writes all manual fields in ONE
transaction (all-or-nothing, or ``only_valid`` = skip the broken employees).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import payroll_calc as calc
from .models import Employee, EmployeeMonthSnapshot, PayrollMonthCalendar
from .payroll import MONTH_NAMES_UZ, calendar_stats
from .payroll_forms import SECTION_SPEC, apply_values, build_values

SCHEMA_VERSION = 'hr5-1'

HEAD_AUTO = PatternFill('solid', fgColor='D9D9D9')
HEAD_MANUAL = PatternFill('solid', fgColor='FFE699')
CELL_MANUAL = PatternFill('solid', fgColor='FFF8DC')

SHEET_NAMES = {
    'summary': 'Maosh jami hisobi',
    'employee': 'Xodim malumoti',
    'calendar': 'Kalendar',
    'tabel': 'Tabel',
    'leave': 'Mehnat tatili',
    'sick': 'VML',
    'trip': 'Xizmat safari',
    'bonus': 'Ustama va mukofot',
    'aid': 'Moddiy yordam',
    'tax': 'Soliq',
    'deduct': 'Ushlanmalar',
    'jshds': 'JShDS forma',
}
FULL_ORDER = ['summary', 'employee', 'calendar', 'tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'tax', 'deduct', 'jshds']
IMPORTABLE = ['employee', 'tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'tax', 'deduct', 'summary']

IDENT_LABELS = ['T/R', 'Tabel raqami', 'Xodim nomi', 'Bo‘lim nomi', 'Lavozimi', 'JShShIR']

# manual column: (label, group | None, key, kind, choices)
M = lambda label, group, key, kind='text', choices=None: (label, group, key, kind, choices)  # noqa: E731

MANUAL: dict[str, list] = {
    'summary': [M('To‘langan summa', None, 'paid', 'num')],
    'tabel': [
        M('Haq to‘lanmaydigan ishlamagan kunlar', None, 'unpaid_days', 'num'),
        M('Haqiqatda ishlangan kunlar yoki bajarilgan ish miqdori', None, 'actual', 'num'),
    ],
    'leave': [
        M('Asosiy ta’til kunlari', None, 'main_days', 'num'),
        M('Imtiyozli ta’til kunlari', None, 'priv_days', 'num'),
        M('Imtiyozli ta’til nomi', None, 'priv_name'),
        M('Qo‘shimcha ta’til kunlari', None, 'extra_days', 'num'),
        M('Qo‘shimcha koeffitsiyent summasi', None, 'coeff_sum', 'num'),
    ],
    'sick': [
        M('Kasallik varaqasi raqami', 'sick', 'number'),
        M('Boshlangan sana', 'sick', 'start', 'date'),
        M('Tugagan sana', 'sick', 'end', 'date'),
        M('Imtiyozli toifa', 'sick', 'privilege', 'choice', calc.SICK_PRIVILEGES),
    ],
    'trip': [
        M('Safar boshlanishi', 'trip', 'start', 'date'),
        M('Safar tugashi', 'trip', 'end', 'date'),
        M('Manzil', 'trip', 'place'),
        M('Maqsad', 'trip', 'purpose'),
        M('Sutkalik jami', 'trip', 'per_diem', 'num'),
        M('Yo‘l xarajati', 'trip', 'travel', 'num'),
        M('Turar joy', 'trip', 'hotel', 'num'),
        M('Boshqa xarajat', 'trip', 'other', 'num'),
        M('Berilgan avans', 'trip', 'advance', 'num'),
        M('Buyruq raqami va sanasi', 'trip', 'order'),
    ],
    'bonus': (
        [M('Ustama hisoblash tartibi', None, 'ustama_base', 'choice', calc.BONUS_BASES)]
        + [M(f'Ustama: {label} (%)', None, key, 'num') for key, label in calc.USTAMA_FIELDS]
        + [M('Mukofot hisoblash tartibi', None, 'mukofot_base', 'choice', calc.BONUS_BASES)]
        + [M(f'Mukofot: {label} (%)', None, key, 'num') for key, label in calc.MUKOFOT_FIELDS]
    ),
    'aid': [
        M('Moddiy yordam turi', 'aid', 'type', 'choice', calc.AID_TYPES),
        M('Hisoblash bazasi', 'aid', 'base', 'choice', calc.AID_BASES),
        M('Hisoblash usuli', 'aid', 'method', 'choice', calc.AID_METHODS),
        M('Foiz yoki koeffitsiyent', 'aid', 'coeff', 'num'),
        M('Aniq summa', 'aid', 'amount', 'num'),
        M('Bo‘nak turi', 'adv', 'type', 'choice', calc.ADVANCE_TYPES),
        M('Bo‘nak berilgan sana', 'adv', 'date', 'date'),
        M('Bo‘nak berilgan summa', 'adv', 'given', 'num'),
        M('Bo‘nak qaytarilgan summa', 'adv', 'repaid', 'num'),
        M('Ish haqidan ushlash (Ha/Yo‘q)', 'adv', 'payroll_deduct', 'bool'),
    ],
    'tax': [
        M('Daromad solig‘i jami stavka (%)', None, 'jshds_rate', 'num'),
        M('YAIT jami stavka (%)', None, 'yait_rate', 'num'),
        M('INPS majburiy stavka (%)', None, 'inps_rate', 'num'),
        M('INPS ixtiyoriy badal (so‘m)', None, 'inps_voluntary', 'num'),
        M('Daromad solig‘i imtiyoz raqami', 'jp', 'number'),
        M('Daromad solig‘i imtiyoz stavkasi (%)', 'jp', 'rate', 'num'),
        M('YAIT imtiyoz raqami', 'yp', 'number'),
        M('YAIT imtiyoz stavkasi (%)', 'yp', 'rate', 'num'),
    ],
    'deduct': [
        M('Majburiy: turi', 'mand', 'type', 'choice', calc.MANDATORY_DEDUCT_TYPES),
        M('Majburiy: asosi (hujjat raqami, sanasi)', 'mand', 'basis'),
        M('Majburiy: foizi (%)', 'mand', 'pct', 'num'),
        M('Majburiy: summasi (so‘m)', 'mand', 'amount', 'num'),
        M('Ariza asosida: turi', 'app', 'type', 'choice', calc.APPLICATION_DEDUCT_TYPES),
        M('Ariza asosida: asosi (hujjat raqami, sanasi)', 'app', 'basis'),
        M('Ariza asosida: foizi (%)', 'app', 'pct', 'num'),
        M('Ariza asosida: summasi (so‘m)', 'app', 'amount', 'num'),
    ],
}

# which calc result lists give the line count per group (for export: one Excel row per line)
GROUP_SOURCE = {
    ('sick', 'sick'): lambda r: r['sick']['lines'],
    ('trip', 'trip'): lambda r: r['trip']['lines'],
    ('aid', 'aid'): lambda r: r['aid']['lines'],
    ('aid', 'adv'): lambda r: r['aid']['adv_lines'],
    ('tax', 'jp'): lambda r: r['tax']['jshds_priv'],
    ('tax', 'yp'): lambda r: r['tax']['yait_priv'],
    ('deduct', 'mand'): lambda r: r['deduct']['mandatory'],
    ('deduct', 'app'): lambda r: r['deduct']['by_app'],
}


def _d(v):
    return v if v is not None else ''


# automatic columns: (label, fn(r) or fn(r, i), per_line)
def _a(label, fn, per_line=False):
    return (label, fn, per_line)


def _line(r_key, list_key, field):
    def fn(r, i):
        lst = r[r_key][list_key]
        return lst[i].get(field, '') if i < len(lst) else ''
    return fn


AUTO: dict[str, list] = {
    'summary': [
        _a('Oy boshiga: korxona qarzi', lambda r: r['summary']['opening_company']),
        _a('Oy boshiga: xodim qarzi', lambda r: r['summary']['opening_employee']),
        _a('Tabel bo‘yicha hisoblangan ish haqi', lambda r: r['summary']['tabel']),
        _a('Mehnat ta’tili', lambda r: r['summary']['leave']),
        _a('Vaqtincha mehnatga layoqatsizlik', lambda r: r['summary']['sick']),
        _a('Xizmat safari to‘lovi', lambda r: r['summary']['trip']),
        _a('Ustamalar va mukofotlar', lambda r: r['summary']['bonus']),
        _a('Moddiy yordam', lambda r: r['summary']['aid']),
        _a('Avans va bo‘nak to‘lovlar', lambda r: r['summary']['advance']),
        _a('Jami hisoblangan daromad', lambda r: r['summary']['jami']),
        _a('Daromad solig‘i stavkasi (%)', lambda r: r['summary']['jshds_rate']),
        _a('Daromad solig‘i summasi', lambda r: r['summary']['jshds']),
        _a('INPS summasi (JShDS tarkibida)', lambda r: r['summary']['inps']),
        _a('Maoshdan ushlanmalar', lambda r: r['summary']['deduct']),
        _a('Xodim qo‘liga hisoblangan maosh', lambda r: r['summary']['net']),
        _a('Oy oxiriga: korxona qarzi', lambda r: r['summary']['close_company']),
        _a('Oy oxiriga: xodim qarzi', lambda r: r['summary']['close_employee']),
        _a('YAIT stavkasi (%)', lambda r: r['summary']['yait_rate']),
        _a('YAIT summasi', lambda r: r['summary']['yait']),
    ],
    'employee': [
        _a('Ish o‘rni tashkil qilingan sana', lambda r: r['snap'].workplace_created),
        _a('Jismoniy shaxs turi', lambda r: r['snap'].person_type_code),
        _a('Hisobot davridagi holati', lambda r: r['snap'].status_code),
        _a('Shartnoma turi', lambda r: r['snap'].contract_type_code),
        _a('Ish vaqti / stavka', lambda r: r['snap'].stavka),
        _a('Ish o‘rni turi', lambda r: r['snap'].workplace_type_code),
        _a('O‘rtacha oylik maosh (oxirgi 12 oy)', lambda r: r['info']['avg_monthly']),
        _a('O‘rtacha kunlik maosh (25,3 ga bo‘lingan)', lambda r: r['info']['avg_daily']),
        _a('Sug‘urta staji jami (oy)', lambda r: r['info']['staj_months']),
    ],
    'tabel': [
        _a('Ish turi', lambda r: dict(EmployeeMonthSnapshot.WORK_CHOICES).get(r['snap'].work_type, '')),
        _a('Haftasiga ish kuni', lambda r: r['snap'].week_days if r['snap'].work_type == '1' else ''),
        _a('Shu oydagi ish kunlari soni', lambda r: r['tabel']['work_days'] if r['snap'].work_type == '1' else ''),
        _a('Mehnat ta’tili va VML sabab ishlamagan kunlar', lambda r: r['tabel']['leave_vml_days'] if r['snap'].work_type == '1' else ''),
        _a('Belgilangan maosh miqdori', lambda r: r['tabel']['salary']),
        _a('Haqiqatda hisoblangan oklad', lambda r: r['tabel']['oklad']),
    ],
    'leave': [
        _a('O‘rtacha oylik', lambda r: r['leave']['avg_monthly']),
        _a('O‘rtacha kunlik', lambda r: r['leave']['avg_daily']),
        _a('Jami ta’til kunlari', lambda r: r['leave']['total_days']),
        _a('Jami ta’til summasi', lambda r: r['leave']['total_sum']),
    ],
    'sick': [
        _a('Sug‘urta staji (oy)', lambda r: r['sick']['staj_months']),
        _a('O‘rtacha oylik', lambda r: r['sick']['avg_monthly']),
        _a('O‘rtacha kunlik', lambda r: r['sick']['avg_daily']),
        _a('Kasallik kalendar kunlari', _line('sick', 'lines', 'cal_days'), True),
        _a('Nafaqa hisoblanadigan kunlar', _line('sick', 'lines', 'benefit_days'), True),
        _a('Nafaqa foizi (%)', _line('sick', 'lines', 'pct'), True),
        _a('Ish beruvchi hisobidan', _line('sick', 'lines', 'employer'), True),
        _a('Davlat jamg‘armasi hisobidan', _line('sick', 'lines', 'state'), True),
        _a('Jami nafaqa', _line('sick', 'lines', 'total'), True),
        _a('Yil boshidan jami kasallik kunlari', lambda r: r['sick']['ytd_days']),
    ],
    'trip': [
        _a('Safar kunlari', _line('trip', 'lines', 'days'), True),
        _a('Jami xarajat', _line('trip', 'lines', 'total'), True),
        _a('Xodimga to‘lanadi', _line('trip', 'lines', 'to_emp'), True),
        _a('Xodim qaytaradi', _line('trip', 'lines', 'back'), True),
    ],
    'bonus': [
        _a('Haqiqatda hisoblangan oklad', lambda r: r['bonus']['oklad']),
        _a('O‘rtacha oylik daromad', lambda r: r['bonus']['avg_monthly']),
        _a('Ustama foizda', lambda r: r['bonus']['u_pct']),
        _a('Ustama so‘mda', lambda r: r['bonus']['ustama']),
        _a('Mukofot foizda', lambda r: r['bonus']['m_pct']),
        _a('Mukofot so‘mda', lambda r: r['bonus']['mukofot']),
        _a('Jami ustama va mukofot', lambda r: r['bonus']['total']),
    ],
    'aid': [
        _a('Haqiqatda hisoblangan oklad', lambda r: r['aid']['oklad']),
        _a('O‘rtacha oylik daromad', lambda r: r['aid']['avg_monthly']),
        _a('Yil boshidan jami moddiy yordam', lambda r: r['aid']['ytd']),
        _a('Moddiy yordam summasi', _line('aid', 'lines', 'sum'), True),
        _a('Shundan soliqdan ozod', _line('aid', 'lines', 'exempt'), True),
        _a('Shundan soliqqa tortiladigan', _line('aid', 'lines', 'taxable'), True),
        _a('Oldingi bo‘naklar bo‘yicha xodim qarzi', lambda r: r['aid']['adv_prev_debt']),
        _a('Qolgan qarzdorlik', lambda r: r['aid']['adv_remaining']),
    ],
    'tax': [
        _a('Soliqqa tortiladigan daromad', lambda r: r['tax']['base']),
        _a('Daromad solig‘i: soliqqa tortiladigan stavka (%)', lambda r: r['tax']['jshds_eff']),
        _a('Daromad solig‘i: hisoblangan soliq', lambda r: r['tax']['jshds']),
        _a('YAIT: soliqqa tortiladigan stavka (%)', lambda r: r['tax']['yait_eff']),
        _a('YAIT: hisoblangan soliq', lambda r: r['tax']['yait']),
        _a('INPS majburiy summa (JShDS tarkibida)', lambda r: r['tax']['inps']),
        _a('Jami ushlanma (JShDS + ixtiyoriy INPS)', lambda r: r['tax']['total_withhold']),
    ],
    'deduct': [
        _a('Qo‘liga tegishli daromad', lambda r: r['deduct']['net_before']),
        _a('Majburiy: hisoblangan summa', _line('deduct', 'mandatory', 'sum'), True),
        _a('Ariza asosida: hisoblangan summa', _line('deduct', 'by_app', 'sum'), True),
        _a('Jami ushlanma', lambda r: r['deduct']['total']),
    ],
    'jshds': [
        _a('Ish o‘rni tashkil qilingan sana', lambda r: r['jshds']['workplace_created']),
        _a('Jismoniy shaxs turi', lambda r: r['jshds']['person_type']),
        _a('Hisobot davrida xodim holati', lambda r: r['jshds']['status_code']),
        _a('Shartnoma turi', lambda r: r['jshds']['contract_type']),
        _a('Ish vaqti (stavka)', lambda r: r['jshds']['stavka']),
        _a('Ish o‘rni turi', lambda r: r['jshds']['workplace_type']),
        _a('Jami hisoblangan daromadlar (yil boshidan)', lambda r: r['jshds']['ytd_income']),
        _a('Shundan hisobot davrida', lambda r: r['jshds']['period_income']),
        _a('Jami hisoblangan soliq (yil boshidan)', lambda r: r['jshds']['ytd_tax']),
        _a('Shundan hisobot davrida', lambda r: r['jshds']['period_tax']),
        _a('Soliq imtiyozlari (raqami; yil boshidan; hisobot davrida)', lambda r: '; '.join(
            f"{p['number']}: {p['ytd']} / {p['period']}" for p in r['jshds']['privileges']
        )),
    ],
}


# ---- cell helpers -----------------------------------------------------------------------------


def _cell(value):
    if value is None:
        return ''
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value
    return value


def _manual_value(spec, values: dict, group, key, i, kind):
    if group is None:
        v = values.get(key, '')
    else:
        store_key = SECTION_SPEC[spec][1][group][0]
        lines = values.get(store_key) or []
        v = lines[i].get(key, '') if i < len(lines) else ''
    if kind == 'bool':
        return 'Ha' if str(v) in ('1', 'on', 'True', 'true') else ''
    if kind == 'date':
        d = calc.parse_date(v)
        return d or ''
    if kind == 'num' and v not in ('', None):
        return float(calc.num(v))
    return v


def _manual_values_for(section: str, res: dict, manual_store: dict) -> dict:
    """Manual values of one employee as stored (tabel 'actual' is prefilled with the automatic value)."""
    vals = dict(manual_store.get(section, {}).get(res['emp_id'], {}))
    if section == 'tabel' and not vals.get('actual'):
        vals['actual'] = str(res['tabel']['actual'])
    if section == 'tabel' and res['snap'].work_type != '1':
        vals.pop('unpaid_days', None)
    return vals


def _ident(res, n):
    snap = res['snap']
    return [n, res['info']['tabel_number'] or '', snap.full_name, snap.department_name, snap.position, snap.pinfl]


def _line_count(section: str, res: dict) -> int:
    counts = [len(fn(res)) for (sec, _), fn in GROUP_SOURCE.items() if sec == section]
    return max(counts + [1])


def _write_section_sheet(ws, section: str, results: list[dict], manual_store: dict, with_data: bool):
    manual_cols = MANUAL.get(section, [])
    auto_cols = AUTO.get(section, [])
    if section == 'employee':
        manual_cols = [
            M('Ish turi (1-Vaqtbay, 2-Ishbay, 3-Kunlik)', None, 'work_type'),
            M('Haftasiga ish kuni (5 yoki 6)', None, 'week_days'),
            M('Belgilangan maosh miqdori', None, 'salary', 'num'),
            M('Ishga kirgunga qadar sug‘urta staji (oy)', None, 'insurance', 'num'),
            M('Tabel raqami (tahrirlash)', None, 'tabel_number', 'num'),
        ]

    headers = IDENT_LABELS + [c[0] for c in auto_cols] + [m[0] for m in manual_cols]
    ws.append(headers)
    n_ident, n_auto = len(IDENT_LABELS), len(auto_cols)
    for idx, h in enumerate(headers, start=1):
        c = ws.cell(row=1, column=idx)
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical='center')
        c.fill = HEAD_MANUAL if idx > n_ident + n_auto else HEAD_AUTO
        ws.column_dimensions[get_column_letter(idx)].width = 18 if idx > 5 else 24
    ws.column_dimensions['F'].width = 17
    ws.row_dimensions[1].height = 48
    ws.freeze_panes = 'D2'

    for n, res in enumerate(results, start=1):
        lines = _line_count(section, res) if with_data else 1
        values = _manual_values_for(section, res, manual_store) if with_data else {}
        for i in range(lines):
            row = _ident(res, n) if i == 0 else ['', '', '', '', '', res['snap'].pinfl]
            for label, fn, per_line in auto_cols:
                if not with_data:
                    row.append('')
                elif per_line:
                    row.append(_cell(fn(res, i)))
                else:
                    row.append(_cell(fn(res)) if i == 0 else '')
            for label, group, key, kind, choices in manual_cols:
                if not with_data:
                    row.append('')
                elif section == 'employee':
                    snap = res['snap']
                    row.append(
                        {
                            'work_type': snap.work_type,
                            'week_days': snap.week_days,
                            'salary': float(snap.salary_amount),
                            'insurance': snap.insurance_tenure_months,
                            'tabel_number': snap.tabel_number or '',
                        }[key]
                        if i == 0
                        else ''
                    )
                elif group is None and i > 0:
                    row.append('')
                else:
                    row.append(_cell(_manual_value(section, values, group, key, i, kind)))
            ws.append(row)
            for idx in range(n_ident + n_auto + 1, len(headers) + 1):
                cell = ws.cell(row=ws.max_row, column=idx)
                cell.fill = CELL_MANUAL
                if isinstance(cell.value, (date, datetime)):
                    cell.number_format = 'DD.MM.YYYY'


def _write_calendar_sheet(ws, year: int, month: int):
    cal = PayrollMonthCalendar.objects.filter(year=year, month=month).first()
    st = calendar_stats(year, month, cal)
    ws.append(['Kalendar (ma’lumot uchun — import qilinmaydi)', f'{MONTH_NAMES_UZ[month]} {year}'])
    ws.append(['Rejim', 'Jami kunlar', 'Dam olish kunlari', 'Qo‘shimcha dam olish', 'Ish kunlari'])
    ws.append(['5 kunlik', st['total_days'], st['rest_5'], st['extra_5'], st['work_5']])
    ws.append(['6 kunlik', st['total_days'], st['rest_6'], st['extra_6'], st['work_6']])
    ws.append(['Korxonada shu oyda ish bo‘lmadi', 'Ha' if cal and cal.no_work else 'Yo‘q'])
    for c in ws[2]:
        c.font = Font(bold=True)
    for col in 'ABCDE':
        ws.column_dimensions[col].width = 26


def _prepare(year: int, month: int, emp_ids=None):
    results = calc.compute_month(year, month)
    ordered = sorted(
        results.values(),
        key=lambda r: ((r['info']['tabel_number'] or 10**9), r['snap'].full_name),
    )
    if emp_ids is not None:
        keep = set(emp_ids)
        ordered = [r for r in ordered if r['emp_id'] in keep]
    manual_store = {}
    for sec, rows in calc.load_manual(year, month).items():
        manual_store[sec] = rows
    return ordered, manual_store


def _to_bytes(wb: Workbook) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_full_workbook(year: int, month: int, with_data: bool = True, prepared=None) -> bytes:
    ordered, manual_store = prepared or _prepare(year, month)
    wb = Workbook()
    wb.remove(wb.active)
    for section in FULL_ORDER:
        ws = wb.create_sheet(SHEET_NAMES[section])
        if section == 'calendar':
            _write_calendar_sheet(ws, year, month)
        else:
            _write_section_sheet(ws, section, ordered, manual_store, with_data)
    meta = wb.create_sheet('meta')
    meta.append(['year', year])
    meta.append(['month', month])
    meta.append(['schema', SCHEMA_VERSION])
    meta.append(['exported_at', timezone.now().strftime('%Y-%m-%d %H:%M:%S')])
    meta.sheet_state = 'hidden'
    return _to_bytes(wb)


def build_section_workbook(section: str, year: int, month: int, with_data: bool = True, emp_ids=None) -> bytes:
    ordered, manual_store = _prepare(year, month, emp_ids)
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAMES.get(section, section)[:31]
    _write_section_sheet(ws, section, ordered, manual_store, with_data)
    meta = wb.create_sheet('meta')
    meta.append(['year', year])
    meta.append(['month', month])
    meta.append(['schema', SCHEMA_VERSION])
    meta.append(['section', section])
    meta.sheet_state = 'hidden'
    return _to_bytes(wb)


def excel_response(content: bytes, filename: str) -> HttpResponse:
    resp = HttpResponse(
        content,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


# ---- import -------------------------------------------------------------------------------------


def _clean(v) -> str:
    if v is None:
        return ''
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v).strip()


def _check(kind, choices, text: str) -> str | None:
    if text == '':
        return None
    if kind == 'num':
        try:
            Decimal(text.replace('\xa0', '').replace(' ', '').replace(',', '.').replace('%', ''))
        except InvalidOperation:
            return f'“{text}” — son emas'
    elif kind == 'date':
        if calc.parse_date(text) is None:
            return f'“{text}” — sana emas (KK.OO.YYYY)'
    elif kind == 'choice' and choices and text not in choices:
        return f'“{text}” — ro‘yxatda yo‘q'
    return None


def _read_sheet(ws, section: str, pinfl_map: dict, errors: list[str]) -> dict[int, dict]:
    """Return ``{emp_id: {'scalars': {...}, 'groups': {...}}}`` read from one sheet."""
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {}
    header = [(_clean(h)) for h in rows[0]]
    col = {h: i for i, h in enumerate(header) if h}
    if 'JShShIR' not in col:
        errors.append(f'«{ws.title}»: “JShShIR” ustuni topilmadi.')
        return {}
    manual_cols = MANUAL.get(section, [])
    if section == 'employee':
        manual_cols = [
            M('Ish turi (1-Vaqtbay, 2-Ishbay, 3-Kunlik)', None, 'work_type'),
            M('Haftasiga ish kuni (5 yoki 6)', None, 'week_days'),
            M('Belgilangan maosh miqdori', None, 'salary', 'num'),
            M('Ishga kirgunga qadar sug‘urta staji (oy)', None, 'insurance', 'num'),
            M('Tabel raqami (tahrirlash)', None, 'tabel_number', 'num'),
        ]
    missing = [m[0] for m in manual_cols if m[0] not in col]
    if missing:
        errors.append(f'«{ws.title}»: ustunlar topilmadi: {", ".join(missing[:4])}')
        return {}

    out: dict[int, dict] = {}
    current = None
    line_idx: dict[tuple[int, str], int] = {}
    for rn, row in enumerate(rows[1:], start=2):
        pinfl = _clean(row[col['JShShIR']]) if col['JShShIR'] < len(row) else ''
        if not pinfl and current is None:
            continue
        if pinfl:
            emp_id = pinfl_map.get(pinfl)
            if emp_id is None:
                errors.append(f'«{ws.title}», qator {rn}: JShShIR {pinfl} topilmadi.')
                current = None
                continue
            if emp_id != current:
                current = emp_id
        slot = out.setdefault(current, {'scalars': {}, 'groups': {}})
        # first row of an employee carries the scalars; continuation rows carry extra lines
        group_values: dict[str, dict] = {}
        for label, group, key, kind, choices in manual_cols:
            idx = col[label]
            raw = row[idx] if idx < len(row) else None
            text = _clean(raw)
            if kind == 'date' and isinstance(raw, (date, datetime)):
                text = (raw.date() if isinstance(raw, datetime) else raw).isoformat()
            problem = _check(kind, choices, text)
            if problem:
                errors.append(f'«{ws.title}», qator {rn}, “{label}”: {problem}')
                slot.setdefault('bad', True)
                continue
            if kind == 'bool':
                text = '1' if text.lower() in ('ha', '1', 'true', 'yes', 'да') else ''
            if group is None:
                if text and key not in slot['scalars']:
                    slot['scalars'][key] = text
                elif key not in slot['scalars']:
                    slot['scalars'][key] = ''
            else:
                group_values.setdefault(group, {})[key] = text
        for group, vals in group_values.items():
            if any(v not in ('', '0') for v in vals.values()):
                i = line_idx.get((current, group), 0)
                slot['groups'].setdefault(group, {})[i] = vals
                line_idx[(current, group)] = i + 1
    return out


def _write_employee_sheet(slot_by_emp: dict, year: int, month: int, errors: list[str]) -> int:
    snaps = {s.employee_id: s for s in EmployeeMonthSnapshot.objects.filter(year=year, month=month).select_related('employee')}
    touched = 0
    for emp_id, slot in slot_by_emp.items():
        snap = snaps.get(emp_id)
        if snap is None:
            continue
        sc = slot['scalars']
        wt = sc.get('work_type', '')[:1]
        if wt in dict(EmployeeMonthSnapshot.WORK_CHOICES):
            snap.work_type = wt
        wd = sc.get('week_days', '')[:1]
        if wd in dict(EmployeeMonthSnapshot.WEEK_CHOICES):
            snap.week_days = wd
        if snap.work_type != EmployeeMonthSnapshot.WORK_TIME:
            snap.week_days = EmployeeMonthSnapshot.WEEK_5
        if sc.get('salary', '') != '':
            snap.salary_amount = calc.q2(sc['salary'])
        if sc.get('insurance', '') != '':
            snap.insurance_tenure_months = max(0, int(calc.num(sc['insurance'])))
        tn = sc.get('tabel_number', '')
        if tn != '':
            number = int(calc.num(tn))
            if Employee.objects.filter(tabel_number=number).exclude(pk=emp_id).exists():
                errors.append(f'{snap.full_name}: {number}-tabel raqami band.')
            elif snap.employee.tabel_number != number:
                snap.employee.tabel_number = number
                snap.employee.save(update_fields=['tabel_number'])
                snap.tabel_number = number
        snap.save()
        touched += 1
    return touched


def _apply(section: str, slot_by_emp: dict, year: int, month: int, results: dict) -> int:
    touched = 0
    for emp_id, slot in slot_by_emp.items():
        if section == 'tabel':
            res = results.get(emp_id)
            slot['scalars']['auto_actual'] = str(res['tabel']['auto_actual']) if res else ''
        values = build_values(section, slot, None, emp_id)
        apply_values(section, emp_id, year, month, values)
        touched += 1
    return touched


def _pinfl_map(year: int, month: int) -> dict[str, int]:
    return {e.pinfl: e.id for e in calc.roster(year, month) if e.pinfl}


def import_full(upload, year: int, month: int, only_valid: bool = False) -> tuple[int, list[str]]:
    try:
        wb = load_workbook(upload, data_only=True)
    except Exception:
        return 0, ['Fayl .xlsx formatida emas yoki buzilgan.']
    if 'meta' not in wb.sheetnames:
        return 0, ['Bu FinAccount eksport fayli emas (“meta” varag‘i yo‘q).']
    meta = {str(r[0]): r[1] for r in wb['meta'].iter_rows(values_only=True) if r and r[0]}
    try:
        if int(meta.get('year')) != year or int(meta.get('month')) != month:
            return 0, [f'Fayl {meta.get("month")}.{meta.get("year")} davri uchun; ekrandagi davr: {month}.{year}.']
    except (TypeError, ValueError):
        return 0, ['“meta” varag‘i noto‘g‘ri.']
    calc.ensure_snapshots(year, month)
    pinfl_map = _pinfl_map(year, month)
    errors: list[str] = []
    parsed: dict[str, dict] = {}
    for section in IMPORTABLE:
        name = SHEET_NAMES[section]
        if name not in wb.sheetnames:
            errors.append(f'«{name}» varag‘i topilmadi.')
            continue
        parsed[section] = _read_sheet(wb[name], section, pinfl_map, errors)
    return _commit(parsed, errors, year, month, only_valid)


def import_section(section: str, upload, year: int, month: int, only_valid: bool = False) -> tuple[int, list[str]]:
    if section not in IMPORTABLE:
        return 0, ['Bu bo‘lim uchun import mavjud emas.']
    try:
        wb = load_workbook(upload, data_only=True)
    except Exception:
        return 0, ['Fayl .xlsx formatida emas yoki buzilgan.']
    if 'meta' not in wb.sheetnames:
        return 0, ['Bu FinAccount eksport fayli emas (“meta” varag‘i yo‘q).']
    meta = {str(r[0]): r[1] for r in wb['meta'].iter_rows(values_only=True) if r and r[0]}
    try:
        if int(meta.get('year')) != year or int(meta.get('month')) != month:
            return 0, [f'Fayl {meta.get("month")}.{meta.get("year")} davri uchun; ekrandagi davr: {month}.{year}.']
    except (TypeError, ValueError):
        return 0, ['“meta” varag‘i noto‘g‘ri.']
    if meta.get('section') and str(meta.get('section')) != section:
        return 0, ['Fayl boshqa bo‘lim uchun tayyorlangan.']
    ws = next((wb[n] for n in wb.sheetnames if n != 'meta'), None)
    if ws is None:
        return 0, ['Faylda varaq yo‘q.']
    calc.ensure_snapshots(year, month)
    errors: list[str] = []
    parsed = {section: _read_sheet(ws, section, _pinfl_map(year, month), errors)}
    return _commit(parsed, errors, year, month, only_valid)


def _commit(parsed: dict, errors: list[str], year: int, month: int, only_valid: bool) -> tuple[int, list[str]]:
    if errors and not only_valid:
        return 0, errors
    results = calc.compute_month(year, month)
    updated = 0
    with transaction.atomic():
        for section, slot_by_emp in parsed.items():
            clean = {k: v for k, v in slot_by_emp.items() if not v.get('bad')}
            if section == 'employee':
                updated += _write_employee_sheet(clean, year, month, errors)
            else:
                updated += _apply(section, clean, year, month, results)
    return updated, errors
