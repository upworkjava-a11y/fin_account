"""Shared helpers for employee creation and generated HR documents."""

from __future__ import annotations

from django.urls import reverse

from .contracts import fmt_money
from .models import Employee, EmployeeDocument
from .services import parse_date


def salary_text(workplace) -> str:
    if workplace.salary_mode == workplace.SALARY_STAFF:
        return 'shtat jadvaliga (ichki tarif rejasiga) muvofiq'
    if workplace.salary_amount is None:
        return '—'
    return f'{fmt_money(workplace.salary_amount)} so‘m (oklad, gross)'


def verify_url(request, doc: EmployeeDocument) -> str:
    return request.build_absolute_uri(reverse('hr_doc_verify', args=[doc.token]))


def add_document(employee, kind, title, blocks, *, number='', doc_date=None, status='Imzolangan'):
    return EmployeeDocument.objects.create(
        employee=employee,
        kind=kind,
        title=title,
        blocks=blocks,
        number=number,
        doc_date=doc_date,
        status=status,
    )


def create_employee_from_stored(workplace, stored: dict, hired_at) -> Employee:
    """Create a new employee, or restore a dismissed card with the same PINFL (HR3 T6)."""
    pinfl = (stored.get('pinfl') or '').strip()
    series = (stored.get('passport_series') or '').strip().upper()
    number = (stored.get('passport_number') or '').strip()
    existing = None
    if pinfl:
        existing = (
            Employee.objects.filter(pinfl=pinfl, status=Employee.STATUS_DISMISSED)
            .order_by('-id')
            .first()
        )
    if existing is None and series and number:
        existing = (
            Employee.objects.filter(
                passport_series__iexact=series,
                passport_number=number,
                status=Employee.STATUS_DISMISSED,
            )
            .order_by('-id')
            .first()
        )
    active = Employee.objects.filter(status=Employee.STATUS_ACTIVE)
    clash = None
    if pinfl:
        clash = active.filter(pinfl=pinfl).first()
    if clash is None and series and number:
        clash = active.filter(passport_series__iexact=series, passport_number=number).first()
    if clash:
        raise ValueError('Bu xodim allaqachon korxona xodimi.')
    fields = dict(
        workplace=workplace,
        status=Employee.STATUS_ACTIVE,
        dismissed_at=None,
        dismissal_reason='',
        dismissal_order_number='',
        dismissal_order_date=None,
        citizenship=stored.get('citizenship') or Employee.CITIZEN_UZ,
        foreign_status=stored.get('foreign_status') or '',
        country=stored.get('country') or '',
        passport_series=(stored.get('passport_series') or '').upper(),
        passport_number=stored.get('passport_number') or '',
        pinfl=pinfl,
        last_name=stored.get('last_name') or '',
        first_name=stored.get('first_name') or '',
        middle_name=stored.get('middle_name') or '',
        birth_date=parse_date(stored.get('birth_date') or ''),
        gender=stored.get('gender') or '',
        phone=stored.get('phone') or '',
        address=stored.get('address') or '',
        hired_at=hired_at,
    )
    if existing:
        for key, value in fields.items():
            setattr(existing, key, value)
        existing.save()
        return existing
    return Employee.objects.create(**fields)
