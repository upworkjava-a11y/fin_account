"""Turn posted payroll tables into manual-input JSON (``PayrollRow.values``).

Field naming used by every section template::

    e<emp>__<key>                    scalar input
    e<emp>__<group>__<i>__<field>    one line of a multi-line group
"""

from __future__ import annotations

import re

from .models import PayrollRow
from .payroll_calc import is_blank, num

_KEY = re.compile(r'^e(\d+)__(.+)$')

# section -> (scalar keys, {group: (storage key, line fields)})
SECTION_SPEC: dict[str, tuple[tuple[str, ...], dict[str, tuple[str, tuple[str, ...]]]]] = {
    'tabel': (('unpaid_days',), {}),
    'leave': (('main_days', 'priv_days', 'priv_name', 'extra_days', 'coeff_sum'), {}),
    'sick': ((), {'sick': ('lines', ('number', 'start', 'end', 'privilege'))}),
    'trip': (
        (),
        {'trip': ('lines', ('start', 'end', 'place', 'purpose', 'per_diem', 'travel', 'hotel', 'other', 'advance', 'order'))},
    ),
    'bonus': (
        (
            'ustama_base', 'mukofot_base',
            'u_extra_work', 'u_volume', 'u_qual', 'u_climate', 'u_harm', 'u_kpi', 'u_other',
            'm_special', 'm_year', 'm_quarter', 'm_holiday', 'm_incentive', 'm_achieve', 'm_other',
        ),
        {},
    ),
    'aid': (
        (),
        {
            'aid': ('aid_lines', ('type', 'base', 'method', 'coeff', 'amount')),
            'adv': ('adv_lines', ('type', 'date', 'given', 'repaid', 'payroll_deduct')),
        },
    ),
    'tax': (
        ('jshds_rate', 'yait_rate', 'inps_rate', 'inps_voluntary'),
        {'jp': ('jshds_priv', ('number', 'rate')), 'yp': ('yait_priv', ('number', 'rate'))},
    ),
    'deduct': (
        (),
        {'mand': ('mandatory', ('type', 'basis', 'pct', 'amount')), 'app': ('by_app', ('type', 'basis', 'pct', 'amount'))},
    ),
    'summary': (('paid',), {}),
}

# A line with none of these filled is dropped (the blank "add new" row).
_LINE_SIGNIFICANT = {
    'sick': ('number', 'start', 'end'),
    'trip': ('start', 'end', 'place', 'purpose', 'per_diem', 'travel', 'hotel', 'other', 'advance', 'order'),
    'aid': ('type', 'amount', 'coeff'),
    'adv': ('type', 'given', 'repaid'),
    'jp': ('number',),
    'yp': ('number',),
    'mand': ('type', 'basis', 'pct', 'amount'),
    'app': ('type', 'basis', 'pct', 'amount'),
}


def parse_post(post, emp_ids: set[int]) -> dict[int, dict]:
    """``{emp_id: {'scalars': {...}, 'groups': {group: {idx: {field: value}}}}}``."""
    out: dict[int, dict] = {}
    for key in post.keys():
        m = _KEY.match(key)
        if not m:
            continue
        emp_id = int(m.group(1))
        if emp_id not in emp_ids:
            continue
        parts = m.group(2).split('__')
        slot = out.setdefault(emp_id, {'scalars': {}, 'groups': {}})
        if len(parts) == 1:
            slot['scalars'][parts[0]] = post.get(key, '')
        elif len(parts) == 3 and parts[1].isdigit():
            slot['groups'].setdefault(parts[0], {}).setdefault(int(parts[1]), {})[parts[2]] = post.get(key, '')
    return out


def build_values(section: str, slot: dict, post, emp_id: int) -> dict:
    scalars_keys, groups = SECTION_SPEC[section]
    values: dict = {}
    for k in scalars_keys:
        if k in slot['scalars']:
            values[k] = str(slot['scalars'][k]).strip()
    for group, (store_key, fields) in groups.items():
        lines = []
        for idx in sorted(slot['groups'].get(group, {})):
            raw = slot['groups'][group][idx]
            line = {f: str(raw.get(f, '')).strip() for f in fields}
            if group == 'adv':
                line['payroll_deduct'] = '1' if raw.get('payroll_deduct') else ''
            sig = _LINE_SIGNIFICANT.get(group, fields)
            if any(not is_blank(line.get(f)) and str(line.get(f)).strip() not in ('0', '0.00') for f in sig):
                lines.append(line)
        values[store_key] = lines
    if section == 'tabel':
        actual = str(slot['scalars'].get('actual', '')).strip()
        auto = str(slot['scalars'].get('auto_actual', '')).strip()
        # Unchanged prefilled value stays "automatic" so later edits of unpaid days still flow through.
        values['actual'] = '' if (actual == '' or (auto != '' and num(actual) == num(auto))) else actual
    return values


def save_section(section: str, post, emp_ids: list[int], year: int, month: int) -> int:
    """Persist posted manual inputs for the listed employees. Returns the number of rows touched."""
    if section not in SECTION_SPEC:
        return 0
    parsed = parse_post(post, set(emp_ids))
    touched = 0
    for emp_id, slot in parsed.items():
        values = build_values(section, slot, post, emp_id)
        row = PayrollRow.objects.filter(year=year, month=month, section=section, employee_id=emp_id).first()
        if values_empty(values):
            # An untouched (blank) form must not count as "data": no row, and a cleared row is removed.
            if row is not None and not row.attachment:
                row.delete()
            elif row is not None:
                row.values = values
                row.save(update_fields=['values'])
            touched += 1
            continue
        if row is None:
            row = PayrollRow(year=year, month=month, section=section, employee_id=emp_id)
        row.values = values
        row.save()
        touched += 1
    return touched


def values_empty(values: dict) -> bool:
    for v in values.values():
        if isinstance(v, list):
            if v:
                return False
        elif not is_blank(v):
            return False
    return True


def apply_values(section: str, emp_id: int, year: int, month: int, values: dict, *, merge: bool = False) -> None:
    """Write already-structured manual values (used by Excel import)."""
    row, _ = PayrollRow.objects.get_or_create(year=year, month=month, section=section, employee_id=emp_id)
    new = dict(row.values or {}) if merge else {}
    new.update(values)
    row.values = new
    row.save(update_fields=['values'])
