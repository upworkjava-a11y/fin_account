"""Real .xlsx templates / export / import for Maosh hisoblash sections."""

from __future__ import annotations

from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Employee, EmployeeMonthSnapshot, PayrollRow
from .payroll import money

# Column headers per section (Uzbek, matching mockups). First columns identify the person.
SECTION_HEADERS = {
    'employee': [
        'T/R',
        'Xodim nomi',
        'Lavozimi',
        'Bo‘linma nomi',
        'JShShIR',
        'Ish o‘rni tashkil qilingan sana',
        'Kod',
        'Holat',
        'Shartnoma',
        'Stavka',
        'Ish turi',
        'Haftasiga ish kuni',
        'Belgilangan maosh',
        'O‘rtacha oylik',
        'O‘rtacha kunlik',
        'Sug‘urta staji (oy)',
    ],
    'tabel': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim nomi',
        'Lavozimi',
        'JShShIR',
        'Ish turi',
        'Haftasiga ish kuni',
        'Shu oydagi ish kunlari',
        'Ta’til/VML kunlari',
        'Ishlanmagan (boshqa)',
        'Haqiqatda ishlangan / hajm',
        'Belgilangan maosh',
        'Haqiqatda hisoblangan oklad',
    ],
    'leave': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'O‘rtacha oylik',
        'O‘rtacha kunlik',
        'Asosiy ta’til',
        'Imtiyozli (soni)',
        'Imtiyozli (nomi)',
        'Qo‘shimcha ta’til',
        'Jami kunlar',
        'Jami summa',
        'Koeffitsiyent summasi',
    ],
    'sick': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Sug‘urta staji (oy)',
        'O‘rtacha oylik',
        'O‘rtacha kunlik',
        'Kasallik varaqasi №',
        'Boshlangan',
        'Tugagan',
        'Kalendar kunlari',
        'Nafaqa kunlari',
        'Imtiyoz',
        '%',
        'Ish beruvchi',
        'Davlat jamg‘armasi',
        'Jami nafaqa',
    ],
    'trip': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Boshlanish',
        'Tugash',
        'Safar kunlari',
        'Manzil',
        'Maqsad',
        'Sutkalik',
        'Yo‘l',
        'Turar joy',
        'Boshqa',
        'Avans',
        'Jami',
        'Xodimga to‘lanadi',
        'Xodim qaytaradi',
        'Buyruq',
    ],
    'bonus': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Oklad',
        'O‘rtacha',
        'Ustama hisoblash tartibi',
        'Mukofot hisoblash tartibi',
        'Staj %',
        'Malaka %',
        'Iqlim %',
        'Zararli %',
        'KPI %',
        'Boshqa %',
        'Muk. chorak',
        'Muk. yil',
        'Jami',
    ],
    'aid': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Oklad',
        'O‘rtacha',
        'YTD yordam',
        'Moddiy yordam turi',
        'Hisoblash bazasi',
        'Hisoblash usuli',
        'Foiz yoki koeffitsiyent',
        'Moddiy yordam summasi',
        'Soliqsiz',
        'Soliqli',
        'Oldingi qarz',
        'Bo‘nak turi',
        'Sana',
        'Berilgan',
        'Qaytarilgan',
        'Qoldiq',
    ],
    'tax': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Daromad',
        'Jami stavka %',
        'Imtiyoz',
        'Hisoblangan soliq',
        'YIT %',
        'YIT',
        'INPS majburiy',
        'INPS ixtiyoriy',
        'Jami ushlanma',
    ],
    'deduct': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim',
        'Lavozimi',
        'JShShIR',
        'Qo‘lga tegishli daromad',
        'Ushlanma 1 turi',
        'Ushlanma 1 asosi',
        'Ushlanma 1 %',
        'Ushlanma 1 summa',
        'Ushlanma 2 turi',
        'Ushlanma 2 asosi',
        'Ushlanma 2 %',
        'Ushlanma 2 summa',
        'Jami ushlanma',
    ],
    'jshds': [
        'T/R',
        'Xodim nomi',
        'Lavozim',
        'JShShIR',
        'Ish o‘rni sana',
        'Jismoniy shaxs turi',
        'Holat',
        'Shartnoma',
        'Stavka',
        'Ish o‘rni turi',
        'YTD daromad',
        'Davr daromadi',
        'JShDS jami',
        'JShDS davr',
        'Imtiyozlar soni',
    ],
    'summary': [
        'T/R',
        'Xodim nomi',
        'Bo‘lim nomi',
        'Lavozimi',
        'JShShIR',
        'Boshlang‘ich qarz',
        'Tabel asosidagi maosh',
        'Ta’til',
        'VML/nafaqa',
        'Xizmat safari',
        'Ustama/mukofot',
        'Moddiy yordam',
        'Bo‘nak',
        'Jami hisoblangan daromad',
        'JShDS %',
        'JShDS',
        'INPS',
        'Boshqa ushlanmalar',
        'To‘lovga',
        'Oy oxiri qarz',
        'To‘langan summa',
    ],
}

SECTION_LABEL = {
    'employee': 'Xodim ma’lumoti',
    'tabel': 'Tabel',
    'leave': 'Mehnat ta’tili',
    'sick': 'Vaqtincha mehnatga layoqatsizlik',
    'trip': 'Xizmat safari',
    'bonus': 'Ustamalar va mukofotlar',
    'aid': 'Moddiy yordam va bo‘naklar',
    'tax': 'Soliq hisob-kitoblari',
    'deduct': 'Maoshdan ushlanmalar',
    'jshds': 'JShDS forma',
    'summary': 'Maosh jami hisobi',
}

# Manual / editable fields mapped from Excel column index (0-based) → values key
# Identity columns (0–4 typically) are ignored on import; match by JShShIR.
IMPORT_MAP = {
    'employee': {
        10: 'work_type',
        11: 'week_days',
        12: 'salary_amount',
        13: 'avg_monthly',
        14: 'avg_daily',
        15: 'insurance_tenure_months',
    },
    'tabel': {9: 'unpaid_days', 10: 'actual_days_or_volume'},
    'leave': {
        7: 'main_days',
        8: 'privilege_days',
        9: 'privilege_name',
        10: 'extra_days',
    },
    'sick': {8: 'sheet_number', 9: 'start', 10: 'end'},
    'trip': {
        5: 'start',
        6: 'end',
        7: 'days',
        8: 'place',
        9: 'purpose',
        10: 'per_diem',
        11: 'travel',
        12: 'hotel',
        13: 'other',
        14: 'advance',
        18: 'order',
    },
    'bonus': {
        7: 'ustama_base',
        8: 'mukofot_base',
        9: 'ustama_staj_pct',
        10: 'ustama_malaka_pct',
        11: 'ustama_iqlim_pct',
        12: 'ustama_zarar_pct',
        13: 'ustama_kpi_pct',
        14: 'ustama_other_pct',
        15: 'muk_quarter',
        16: 'muk_year',
    },
    'aid': {
        8: 'aid_type',
        9: 'aid_base',
        10: 'aid_method',
        11: 'aid_coeff',
        12: 'aid_sum',
        13: 'tax_free',
        14: 'taxable',
        16: 'adv_type',
        17: 'adv_date',
        18: 'adv_given',
        19: 'adv_repaid',
    },
    'tax': {6: 'rate', 7: 'privilege_name', 12: 'inps_voluntary'},
    'deduct': {
        6: 'd1_type',
        7: 'd1_basis',
        8: 'd1_pct',
        9: 'd1_sum',
        10: 'd2_type',
        11: 'd2_basis',
        12: 'd2_pct',
        13: 'd2_sum',
    },
    'summary': {20: 'paid'},
    'jshds': {},
}

HEADER_FILL = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT = Font(color='FFFFFF', bold=True, size=11)
MANUAL_FILL = PatternFill('solid', fgColor='FFF2CC')


def _section_db_key(section: str) -> str:
    return {
        'summary': PayrollRow.SECTION_SUMMARY,
        'tabel': PayrollRow.SECTION_TABEL,
        'leave': PayrollRow.SECTION_LEAVE,
        'sick': PayrollRow.SECTION_SICK,
        'trip': PayrollRow.SECTION_TRIP,
        'bonus': PayrollRow.SECTION_BONUS,
        'aid': PayrollRow.SECTION_AID,
        'tax': PayrollRow.SECTION_TAX,
        'deduct': PayrollRow.SECTION_DEDUCT,
        'jshds': PayrollRow.SECTION_JSHDS,
    }.get(section, section)


def _style_header(ws, headers, manual_cols: set[int] | None = None):
    manual_cols = manual_cols or set()
    for col, title in enumerate(headers, start=1):
        cell = ws.cell(1, col, title)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
        width = max(12, min(28, len(title) + 2))
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[1].height = 36
    ws.freeze_panes = 'B2'
    # Highlight editable columns in row 2 sample style note
    for col in manual_cols:
        cell = ws.cell(1, col + 1)
        cell.fill = PatternFill('solid', fgColor='C65911')


def _deduct_export_row(ident: list, v: dict) -> list:
    items = list(v.get('items') or [])
    while len(items) < 2:
        items.append({})
    i1, i2 = items[0], items[1]
    return ident + [
        v.get('net_before', ''),
        i1.get('type', ''),
        i1.get('basis', ''),
        i1.get('pct', ''),
        i1.get('sum', ''),
        i2.get('type', ''),
        i2.get('basis', ''),
        i2.get('pct', ''),
        i2.get('sum', ''),
        v.get('total', ''),
    ]


def _identity(snap, emp, n: int) -> list:
    if snap:
        return [
            n,
            snap.full_name,
            getattr(snap, 'department_name', '') or '',
            snap.position,
            snap.pinfl,
        ]
    return [
        n,
        emp.full_name,
        emp.workplace.department.name_uz,
        emp.workplace.title_uz,
        emp.pinfl,
    ]


def _row_values_for_export(section: str, snap, emp, values: dict, n: int) -> list:
    v = values or {}
    if section == 'employee':
        return [
            n,
            snap.full_name if snap else emp.full_name,
            snap.position if snap else emp.workplace.title_uz,
            snap.department_name if snap else emp.workplace.department.name_uz,
            snap.pinfl if snap else emp.pinfl,
            snap.workplace_created.strftime('%d.%m.%Y') if snap and snap.workplace_created else '',
            snap.person_type_code if snap else '1',
            snap.status_code if snap else '1',
            snap.contract_type_code if snap else '1',
            str(snap.stavka) if snap else '',
            snap.get_work_type_display() if snap else '',
            snap.get_week_days_display() if snap else '',
            str(snap.salary_amount) if snap else '',
            str(snap.avg_monthly) if snap else '',
            str(snap.avg_daily) if snap else '',
            snap.insurance_tenure_months if snap else 0,
        ]
    ident = _identity(snap, emp, n)
    # For jshds identity is without department
    if section == 'jshds':
        ident = [
            n,
            snap.full_name if snap else emp.full_name,
            snap.position if snap else emp.workplace.title_uz,
            snap.pinfl if snap else emp.pinfl,
        ]

    maps = {
        'tabel': ident
        + [
            v.get('work_type', ''),
            v.get('week_days', ''),
            v.get('month_work_days', ''),
            v.get('leave_sick_days', ''),
            v.get('unpaid_days', ''),
            v.get('actual_days_or_volume', ''),
            v.get('salary', ''),
            v.get('calculated_oklad', ''),
        ],
        'leave': ident
        + [
            v.get('avg_monthly', ''),
            v.get('avg_daily', ''),
            v.get('main_days', ''),
            v.get('privilege_days', ''),
            v.get('privilege_name', ''),
            v.get('extra_days', ''),
            v.get('total_days', ''),
            v.get('total_sum', ''),
            v.get('coeff_sum', ''),
        ],
        'sick': ident
        + [
            v.get('insurance_months', ''),
            v.get('avg_monthly', ''),
            v.get('avg_daily', ''),
            v.get('sheet_number', ''),
            v.get('start', ''),
            v.get('end', ''),
            v.get('calendar_days', ''),
            v.get('benefit_days', ''),
            v.get('privilege', ''),
            v.get('percent', ''),
            v.get('employer_share', ''),
            v.get('state_share', ''),
            v.get('total', ''),
        ],
        'trip': ident
        + [
            v.get('start', ''),
            v.get('end', ''),
            v.get('days', ''),
            v.get('place', ''),
            v.get('purpose', ''),
            v.get('per_diem', ''),
            v.get('travel', ''),
            v.get('hotel', ''),
            v.get('other', ''),
            v.get('advance', ''),
            v.get('total_cost', ''),
            v.get('pay_to_emp', ''),
            v.get('emp_returns', ''),
            v.get('order', ''),
        ],
        'bonus': ident
        + [
            v.get('oklad', ''),
            v.get('avg', ''),
            v.get('ustama_base') or v.get('base', ''),
            v.get('mukofot_base') or v.get('base', ''),
            v.get('ustama_staj_pct', ''),
            v.get('ustama_malaka_pct', ''),
            v.get('ustama_iqlim_pct', ''),
            v.get('ustama_zarar_pct', ''),
            v.get('ustama_kpi_pct', ''),
            v.get('ustama_other_pct', ''),
            v.get('muk_quarter', ''),
            v.get('muk_year', ''),
            v.get('total', ''),
        ],
        'aid': ident
        + [
            v.get('salary', ''),
            v.get('avg', ''),
            v.get('ytd_aid', ''),
            v.get('aid_type', ''),
            v.get('aid_base', ''),
            v.get('aid_method', ''),
            v.get('aid_coeff', ''),
            v.get('aid_sum', ''),
            v.get('tax_free', ''),
            v.get('taxable', ''),
            v.get('prev_debt', ''),
            v.get('adv_type', ''),
            v.get('adv_date', ''),
            v.get('adv_given', ''),
            v.get('adv_repaid', ''),
            v.get('adv_left', ''),
        ],
        'tax': ident
        + [
            v.get('income', ''),
            v.get('rate', ''),
            v.get('privilege_name', ''),
            v.get('tax', ''),
            v.get('social_rate', ''),
            v.get('social', ''),
            v.get('inps_mandatory', ''),
            v.get('inps_voluntary', ''),
            v.get('total_withhold', ''),
        ],
        'deduct': _deduct_export_row(ident, v),
        'jshds': ident
        + [
            v.get('workplace_created', ''),
            v.get('person_type', ''),
            v.get('status_in_period', ''),
            v.get('contract_type', ''),
            v.get('stavka', ''),
            v.get('workplace_type', ''),
            v.get('ytd_income', ''),
            v.get('period_income', ''),
            v.get('jshds_total', ''),
            v.get('jshds_period', ''),
            len(v.get('privileges') or []) or '—',
        ],
        'summary': ident
        + [
            v.get('opening_debt', ''),
            v.get('base_salary', ''),
            v.get('leave_pay', ''),
            v.get('sick_pay', ''),
            v.get('trip_pay', ''),
            v.get('bonus', ''),
            v.get('aid', ''),
            v.get('advance', ''),
            v.get('total_income', ''),
            v.get('jshds_pct', ''),
            v.get('jshds', ''),
            v.get('inps', ''),
            v.get('other_deduct', ''),
            v.get('to_pay', ''),
            v.get('closing_debt', ''),
            v.get('paid', ''),
        ],
    }
    return maps.get(section, ident)


def build_workbook(section: str, *, with_data: bool, year: int, month: int, emp_ids: list[int] | None = None) -> bytes:
    headers = SECTION_HEADERS.get(section)
    if not headers:
        raise ValueError(f'Unknown section: {section}')

    wb = Workbook()
    ws = wb.active
    label = SECTION_LABEL.get(section, section)
    ws.title = label[:31]
    manual = set(IMPORT_MAP.get(section, {}).keys())
    _style_header(ws, headers, manual)

    # Instruction row note
    ws.append([])
    note = ws.cell(2, 1, f'{label} — {month:02d}.{year}. JShShIR bo‘yicha import. To‘q sariq ustunlar = qo‘lda.')
    note.font = Font(italic=True, color='666666', size=9)

    start_row = 3
    if with_data:
        snap_map = {
            s.employee_id: s
            for s in EmployeeMonthSnapshot.objects.filter(year=year, month=month)
        }
        if section == 'employee':
            qs = EmployeeMonthSnapshot.objects.filter(year=year, month=month)
            if emp_ids is not None:
                qs = qs.filter(employee_id__in=emp_ids)
            for i, snap in enumerate(qs.select_related('employee'), start=1):
                for col, val in enumerate(_row_values_for_export(section, snap, snap.employee, {}, i), start=1):
                    ws.cell(start_row + i - 1, col, val)
        else:
            db_key = _section_db_key(section)
            qs = PayrollRow.objects.filter(year=year, month=month, section=db_key).select_related(
                'employee__workplace__department'
            )
            if emp_ids is not None:
                qs = qs.filter(employee_id__in=emp_ids)
            for i, row in enumerate(qs, start=1):
                snap = snap_map.get(row.employee_id)
                vals = _row_values_for_export(section, snap, row.employee, row.values or {}, i)
                for col, val in enumerate(vals, start=1):
                    cell = ws.cell(start_row + i - 1, col, val)
                    if (col - 1) in manual:
                        cell.fill = MANUAL_FILL
    else:
        # Empty template with 5 blank rows for filling
        for i in range(5):
            for col in range(1, len(headers) + 1):
                cell = ws.cell(start_row + i, col, '')
                if (col - 1) in manual:
                    cell.fill = MANUAL_FILL
            ws.cell(start_row + i, 1, i + 1)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def excel_response(content: bytes, filename: str) -> HttpResponse:
    resp = HttpResponse(
        content,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


def import_workbook(section: str, uploaded, year: int, month: int) -> tuple[int, list[str]]:
    """Apply uploaded Excel into DB. Returns (updated_count, errors)."""
    errors: list[str] = []
    try:
        wb = load_workbook(uploaded, data_only=True)
    except Exception as exc:
        return 0, [f'Excel ochilmadi: {exc}']
    ws = wb.active
    headers = SECTION_HEADERS.get(section) or []
    # Find header row (row 1)
    pinfl_col = None
    for col, title in enumerate(headers, start=1):
        if 'JShShIR' in title or 'JSSHIR' in title.upper():
            pinfl_col = col
            break
    if not pinfl_col:
        return 0, ['JShShIR ustuni topilmadi.']

    field_map = IMPORT_MAP.get(section, {})
    updated = 0
    db_key = _section_db_key(section)

    for row_idx in range(3, ws.max_row + 1):
        pinfl = ws.cell(row_idx, pinfl_col).value
        if pinfl is None or str(pinfl).strip() in ('', 'None'):
            continue
        pinfl = str(pinfl).strip()
        emp = Employee.objects.filter(pinfl=pinfl, status=Employee.STATUS_ACTIVE).first()
        if not emp:
            errors.append(f'Qator {row_idx}: JShShIR {pinfl} topilmadi.')
            continue

        if section == 'employee':
            snap = EmployeeMonthSnapshot.objects.filter(year=year, month=month, employee=emp).first()
            if not snap:
                errors.append(f'Qator {row_idx}: oy snapshot yo‘q ({pinfl}).')
                continue
            for col_idx, key in field_map.items():
                raw = ws.cell(row_idx, col_idx + 1).value
                if raw is None:
                    continue
                text = str(raw).strip()
                if key == 'work_type':
                    if text.startswith('2') or 'Ishbay' in text:
                        snap.work_type = EmployeeMonthSnapshot.WORK_PIECE
                    elif text.startswith('3') or 'Kunlik' in text:
                        snap.work_type = EmployeeMonthSnapshot.WORK_DAY
                    else:
                        snap.work_type = EmployeeMonthSnapshot.WORK_TIME
                elif key == 'week_days':
                    snap.week_days = EmployeeMonthSnapshot.WEEK_6 if '6' in text else EmployeeMonthSnapshot.WEEK_5
                elif key == 'insurance_tenure_months':
                    try:
                        snap.insurance_tenure_months = int(float(text.replace(',', '.')))
                    except ValueError:
                        pass
                elif key in ('salary_amount', 'avg_monthly', 'avg_daily'):
                    setattr(snap, key, money(text.replace(',', '.').replace(' ', '')))
            snap.save()
            updated += 1
            continue

        row_obj = PayrollRow.objects.filter(year=year, month=month, section=db_key, employee=emp).first()
        if not row_obj:
            row_obj = PayrollRow.objects.create(year=year, month=month, section=db_key, employee=emp, values={})
        vals = dict(row_obj.values or {})
        if section == 'deduct':
            items = [
                {
                    'type': str(ws.cell(row_idx, 7).value or ''),
                    'basis': str(ws.cell(row_idx, 8).value or ''),
                    'pct': str(ws.cell(row_idx, 9).value or '0'),
                    'sum': str(ws.cell(row_idx, 10).value or '0'),
                },
                {
                    'type': str(ws.cell(row_idx, 11).value or ''),
                    'basis': str(ws.cell(row_idx, 12).value or ''),
                    'pct': str(ws.cell(row_idx, 13).value or '0'),
                    'sum': str(ws.cell(row_idx, 14).value or '0'),
                },
            ]
            vals['items'] = items
            vals['total'] = str(sum(money(it['sum']) for it in items))
        else:
            for col_idx, key in field_map.items():
                raw = ws.cell(row_idx, col_idx + 1).value
                if raw is None:
                    continue
                vals[key] = str(raw).strip()
        row_obj.values = vals
        row_obj.save(update_fields=['values'])
        updated += 1

    return updated, errors
