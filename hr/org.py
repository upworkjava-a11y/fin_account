"""Department tree, close/delete rules, person lookup and document numbers (HR7)."""

from __future__ import annotations

import re
from datetime import date

from django.db.models import Q
from django.utils import timezone

from .models import Department, Employee, HrOrder, LaborContract, Workplace


def open_departments():
    return Department.objects.filter(closed_at__isnull=True)


def open_workplaces():
    return Workplace.objects.filter(closed_at__isnull=True, department__closed_at__isnull=True)


def descendant_ids(dept: Department) -> set[int]:
    ids: set[int] = set()
    stack = list(Department.objects.filter(parent=dept, closed_at__isnull=True).values_list('id', flat=True))
    while stack:
        pk = stack.pop()
        if pk in ids:
            continue
        ids.add(pk)
        stack.extend(Department.objects.filter(parent_id=pk, closed_at__isnull=True).values_list('id', flat=True))
    return ids


def tree_active_count(dept: Department) -> int:
    ids = descendant_ids(dept) | {dept.id}
    return Workplace.objects.filter(
        department_id__in=ids,
        closed_at__isnull=True,
        status=Workplace.STATUS_OCCUPIED,
    ).count()


def blocking_department(dept: Department) -> Department | None:
    """First open node in this subtree that still has an active employee."""
    ids = [dept.id, *sorted(descendant_ids(dept))]
    for pk in ids:
        node = Department.objects.filter(pk=pk, closed_at__isnull=True).first()
        if node and node.employee_count:
            return node
    return None


def workplace_has_history(wp: Workplace) -> bool:
    if wp.staff.exists():
        return True
    if wp.contracts.exists() or wp.orders.exists():
        return True
    return False


def close_workplace(wp: Workplace) -> str:
    """Hard-delete a never-used vacant seat; otherwise hide it and keep history."""
    if wp.status == Workplace.STATUS_OCCUPIED:
        return 'occupied'
    if workplace_has_history(wp):
        wp.closed_at = timezone.now()
        wp.save(update_fields=['closed_at'])
        return 'closed'
    wp.delete()
    return 'deleted'


def close_department(dept: Department) -> tuple[int, int]:
    """Close an empty department and its empty descendants. Returns (seats, child depts)."""
    now = timezone.now()
    child_ids = descendant_ids(dept)
    seats = 0
    for wp in Workplace.objects.filter(department_id__in=child_ids | {dept.id}, closed_at__isnull=True):
        close_workplace(wp)
        seats += 1
    for child in Department.objects.filter(pk__in=child_ids, closed_at__isnull=True):
        if workplace_dept_has_history(child):
            child.closed_at = now
            child.save(update_fields=['closed_at'])
        else:
            child.delete()
    if workplace_dept_has_history(dept) or Department.objects.filter(parent=dept).exists():
        dept.closed_at = now
        dept.save(update_fields=['closed_at'])
    else:
        dept.delete()
    return seats, len(child_ids)


def workplace_dept_has_history(dept: Department) -> bool:
    return Workplace.objects.filter(department=dept).filter(
        Q(staff__isnull=False) | Q(contracts__isnull=False) | Q(orders__isnull=False) | Q(closed_at__isnull=False)
    ).exists()


def dept_options(departments, lang='uz', exclude_ids=None):
    """Indented tree rows for a <select>. Root first, children directly under the parent."""
    exclude_ids = set(exclude_ids or [])
    rows = []
    by_parent: dict = {}
    items = [d for d in departments if d.id not in exclude_ids and not d.closed_at]
    for d in items:
        by_parent.setdefault(d.parent_id, []).append(d)
    for kids in by_parent.values():
        kids.sort(key=lambda x: (x.sort_order, x.id))

    def walk(parent_id, depth):
        for d in by_parent.get(parent_id, []):
            rows.append({
                'id': d.id,
                'value': 'none' if d.is_none else str(d.id),
                'label': ('\u00a0\u00a0' * depth) + d.display_name(lang),
                'depth': depth,
                'is_none': d.is_none,
            })
            walk(d.id, depth + 1)

    roots = [d for d in items if d.is_none]
    if not roots:
        roots = [d for d in items if d.parent_id is None]
    for root in roots:
        rows.append({
            'id': root.id,
            'value': 'none' if root.is_none else str(root.id),
            'label': root.display_name(lang),
            'depth': 0,
            'is_none': root.is_none,
        })
        walk(root.id, 1)
    seen = {r['id'] for r in rows}
    for d in items:
        if d.id not in seen:
            rows.append({
                'id': d.id,
                'value': str(d.id),
                'label': d.display_name(lang),
                'depth': 0,
                'is_none': d.is_none,
            })
    return rows


def name_taken(parent: Department | None, name_uz: str, exclude_id=None) -> bool:
    qs = Department.objects.filter(closed_at__isnull=True, parent=parent, name_uz__iexact=name_uz.strip())
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs.exists()


def next_prefixed_number(prefix: str) -> str:
    """Next number for a prefix such as E-, using the highest suffix of this year + 1."""
    pat = re.compile(rf'^{re.escape(prefix)}(\d+)$', re.I)
    year = date.today().year
    top = 0
    for number in LaborContract.objects.filter(contract_date__year=year).values_list('contract_number', flat=True):
        m = pat.match((number or '').strip())
        if m:
            top = max(top, int(m.group(1)))
    for number in HrOrder.objects.filter(date__year=year).values_list('number', flat=True):
        m = pat.match((number or '').strip())
        if m:
            top = max(top, int(m.group(1)))
    return f'{prefix}{top + 1}'


def number_taken(number: str, *, exclude_contract_id=None, exclude_order_id=None) -> bool:
    number = (number or '').strip()
    if not number:
        return False
    contracts = LaborContract.objects.filter(contract_number=number)
    orders = HrOrder.objects.filter(number=number)
    if exclude_contract_id:
        contracts = contracts.exclude(pk=exclude_contract_id)
    if exclude_order_id:
        orders = orders.exclude(pk=exclude_order_id)
    return contracts.exists() or orders.exists()


def _prefer_active(qs):
    active = qs.filter(status=Employee.STATUS_ACTIVE).order_by('-id').first()
    return active or qs.order_by('-id').first()


def find_people(pinfl: str, series: str, number: str):
    """Return (by_pinfl, by_passport). An active card wins over an older dismissed one."""
    pinfl = (pinfl or '').strip()
    series = (series or '').strip().upper()
    number = (number or '').strip()
    by_pinfl = None
    by_passport = None
    if pinfl:
        by_pinfl = _prefer_active(Employee.objects.filter(pinfl=pinfl))
    if series and number:
        by_passport = _prefer_active(
            Employee.objects.filter(passport_series__iexact=series, passport_number=number)
        )
    return by_pinfl, by_passport


def person_conflict(pinfl: str, series: str, number: str):
    """Classify a hire attempt.

    Returns dict:
      kind: 'ok' | 'active' | 'dismissed' | 'conflict'
      employee: the matched card or None
    """
    by_pinfl, by_passport = find_people(pinfl, series, number)
    if by_pinfl and by_passport and by_pinfl.pk != by_passport.pk:
        return {'kind': 'conflict', 'employee': by_pinfl, 'other': by_passport}
    person = by_pinfl or by_passport
    if not person:
        return {'kind': 'ok', 'employee': None}
    if person.status == Employee.STATUS_ACTIVE:
        return {'kind': 'active', 'employee': person}
    return {'kind': 'dismissed', 'employee': person}


def dept_path(dept: Department, lang='uz') -> str:
    names = []
    node = dept
    guard = 0
    while node and guard < 20:
        if not node.is_none:
            names.append(node.display_name(lang))
        node = node.parent
        guard += 1
    names.reverse()
    return ' / '.join(names) if names else (dept.display_name(lang) if dept else '')
