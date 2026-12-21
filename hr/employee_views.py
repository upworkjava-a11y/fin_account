"""Employee card, dismissal, documents and archive (HR 2 TZ)."""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from . import contract_texts as T
from .access import demo_seed, guest_stop
from .contracts import build_dismiss_order_blocks, org_profile
from .doc_utils import add_document, verify_url
from .models import (
    Department,
    Employee,
    EmployeeDocument,
    HrOrder,
    LaborContract,
    Workplace,
)
from .pdfgen import render_pdf
from .services import (
    format_date,
    parse_date,
    parse_money,
    validate_foreign_personal,
    validate_uz_personal,
)

ALLOWED_UPLOADS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.jpg', '.jpeg', '.png', '.txt'}
MAX_UPLOAD = 10 * 1024 * 1024


def _form_from_instance(emp, contract, wp):
    data = (contract.data if contract else {}) or {}
    return {
        'last_name': emp.last_name,
        'first_name': emp.first_name,
        'middle_name': emp.middle_name,
        'birth_date': format_date(emp.birth_date) if emp.birth_date else '',
        'gender': emp.gender,
        'foreign_status': emp.foreign_status,
        'country': emp.country,
        'passport_series': emp.passport_series,
        'passport_number': emp.passport_number,
        'pinfl': emp.pinfl,
        'phone': emp.phone,
        'email': emp.email,
        'address': emp.address,
        'department_id': str(wp.department_id),
        'stavka': f'{wp.stavka:.2f}',
        'salary_staff': wp.salary_mode == Workplace.SALARY_STAFF,
        'salary_amount': f'{wp.salary_amount:.0f}' if wp.salary_amount else '',
        'contract_number': contract.contract_number if contract else '',
        'contract_date': format_date(contract.contract_date) if contract and contract.contract_date else '',
        'indefinite': contract.indefinite if contract else True,
        'end_date': format_date(contract.end_date) if contract and contract.end_date else '',
        'contract_type': contract.contract_type if contract else LaborContract.TYPE_MAIN,
        'start_date': format_date(contract.start_date) if contract and contract.start_date else format_date(emp.hired_at),
        'order_number': contract.order_number if contract else '',
        'order_date': format_date(contract.order_date) if contract and contract.order_date else '',
        'hours_mode': data.get('hours_mode', 'normal'),
        'week_days': data.get('week_days', '5'),
        'week_hours': data.get('week_hours', '40'),
        'leave_main': data.get('leave_main', '21'),
        'leave_extra': data.get('leave_extra', '0'),
        'insurance_tenure_months': str(emp.insurance_tenure_months or 0),
    }


def _form_from_post(post, base):
    f = dict(base)
    for key in (
        'last_name', 'first_name', 'middle_name', 'birth_date', 'gender', 'foreign_status', 'country',
        'passport_series', 'passport_number', 'pinfl', 'phone', 'email', 'address', 'department_id',
        'stavka', 'salary_amount', 'contract_number', 'contract_date', 'end_date', 'contract_type',
        'start_date', 'order_number', 'order_date', 'hours_mode', 'week_days', 'week_hours',
        'leave_main', 'leave_extra', 'insurance_tenure_months',
    ):
        if key in post:
            f[key] = (post.get(key) or '').strip()
    f['salary_staff'] = post.get('salary_staff') == 'on'
    f['indefinite'] = post.get('indefinite') == 'on'
    f['passport_series'] = f['passport_series'].upper()
    return f


def _validate_card(f, emp, has_contract):
    errors = []
    if emp.citizenship == Employee.CITIZEN_FOREIGN:
        errors += validate_foreign_personal(f)
    else:
        errors += validate_uz_personal(f)
    if not Department.objects.filter(pk=f['department_id']).exists():
        errors.append('Bo‘limni tanlang.')
    try:
        stavka = Decimal(f['stavka'].replace(',', '.'))
        if stavka <= 0 or stavka > Decimal('1.5'):
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        errors.append('Stavka noto‘g‘ri.')
    if not f['salary_staff'] and parse_money(f['salary_amount']) is None:
        errors.append('Oklad summasini kiriting yoki shtat jadvalini belgilang.')
    if has_contract:
        cdate = parse_date(f['contract_date'])
        if not f['contract_number']:
            errors.append('Shartnoma raqami majburiy.')
        if not cdate:
            errors.append('Shartnoma sanasi noto‘g‘ri.')
        if not f['indefinite'] and not parse_date(f['end_date']):
            errors.append('Tugash sanasini kiriting yoki Muddatsiz ni belgilang.')
        if not parse_date(f['start_date']):
            errors.append('Ish boshlangan sana noto‘g‘ri.')
        if f['order_date'] and not parse_date(f['order_date']):
            errors.append('Buyruq sanasi noto‘g‘ri.')
        odate = parse_date(f['order_date'])
        if cdate and odate and odate < cdate:
            errors.append('Buyruq sanasi mehnat shartnomasi tuzilgan sanadan oldin bo‘lishi mumkin emas.')
    for key, label in (('leave_main', 'Asosiy ta’til'), ('leave_extra', 'Qo‘shimcha ta’til')):
        if f[key] and not f[key].isdigit():
            errors.append(f'{label} kunlari son bo‘lishi kerak.')
    return errors


def _save_card(emp, contract, wp, f):
    emp.last_name = f['last_name']
    emp.first_name = f['first_name']
    emp.middle_name = f['middle_name']
    emp.birth_date = parse_date(f['birth_date'])
    emp.gender = f['gender']
    emp.passport_series = f['passport_series']
    emp.passport_number = f['passport_number']
    emp.pinfl = f['pinfl']
    try:
        emp.insurance_tenure_months = max(0, int(f.get('insurance_tenure_months') or 0))
    except (TypeError, ValueError):
        emp.insurance_tenure_months = 0
    emp.phone = f['phone']
    emp.email = f['email']
    emp.address = f['address']
    if emp.citizenship == Employee.CITIZEN_FOREIGN:
        emp.foreign_status = f['foreign_status']
        emp.country = f['country']
    emp.save()

    stavka = Decimal(f['stavka'].replace(',', '.'))
    wp.department_id = int(f['department_id'])
    wp.stavka = stavka
    if f['salary_staff']:
        wp.salary_mode = Workplace.SALARY_STAFF
        wp.salary_amount = None
    else:
        wp.salary_mode = Workplace.SALARY_AMOUNT
        wp.salary_amount = parse_money(f['salary_amount'])
    wp.save()

    if contract:
        contract.contract_number = f['contract_number']
        contract.contract_date = parse_date(f['contract_date'])
        contract.indefinite = f['indefinite']
        contract.end_date = None if f['indefinite'] else parse_date(f['end_date'])
        contract.contract_type = f['contract_type'] or LaborContract.TYPE_MAIN
        contract.start_date = parse_date(f['start_date'])
        contract.stavka = stavka
        contract.order_number = f['order_number']
        contract.order_date = parse_date(f['order_date'])
        data = dict(contract.data or {})
        for key in ('hours_mode', 'week_days', 'week_hours', 'leave_main', 'leave_extra'):
            data[key] = f[key]
        contract.data = data
        contract.save()
        if contract.start_date:
            emp.hired_at = contract.start_date
            emp.save(update_fields=['hired_at'])


@require_http_methods(['GET', 'POST'])
def employee_card(request, employee_id):
    demo_seed(request)
    emp = get_object_or_404(Employee.objects.select_related('workplace__department'), pk=employee_id)
    wp = emp.workplace
    contract = emp.current_contract
    editable = emp.is_active
    base = _form_from_instance(emp, contract, wp)
    form = base
    errors: list[str] = []
    dismiss_errors: list[str] = []
    dismiss_form = {
        'dismiss_date': '',
        'order_number': f"BY-{HrOrder.objects.count() + 1:03d}",
        'order_date': date.today().strftime('%d.%m.%Y'),
        'reason': '',
    }
    open_dismiss = False
    active_tab = request.GET.get('tab', 'personal')

    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        if action == 'save' and editable:
            form = _form_from_post(request.POST, base)
            errors = _validate_card(form, emp, contract is not None)
            active_tab = request.POST.get('active_tab', active_tab)
            if not errors:
                _save_card(emp, contract, wp, form)
                messages.success(request, 'Xodim ma’lumotlari saqlandi.')
                return redirect(f"{reverse('hr_employee_card', args=[emp.pk])}?tab={active_tab}")
        elif action == 'dismiss' and editable:
            blocked = guest_stop(request, reverse('hr_employee_card', args=[emp.pk]))
            if blocked:
                return blocked
            open_dismiss = True
            dismiss_form = {
                'dismiss_date': (request.POST.get('dismiss_date') or '').strip(),
                'order_number': (request.POST.get('order_number') or '').strip(),
                'order_date': (request.POST.get('order_date') or '').strip(),
                'reason': (request.POST.get('reason') or '').strip(),
            }
            ddate = parse_date(dismiss_form['dismiss_date'])
            odate = parse_date(dismiss_form['order_date'])
            if not ddate:
                dismiss_errors.append('Mehnat shartnomasini bekor qilish sanasini kiriting.')
            if not dismiss_form['order_number']:
                dismiss_errors.append('Buyruq raqami majburiy.')
            if not odate:
                dismiss_errors.append('Buyruq sanasini kiriting.')
            if dismiss_form['reason'] not in T.DISMISSAL_REASONS:
                dismiss_errors.append('Bekor qilish sababini ro‘yxatdan tanlang.')
            started = (contract.start_date if contract and contract.start_date else emp.hired_at)
            if ddate and started and ddate < started:
                dismiss_errors.append('Bekor qilish sanasi ish boshlangan sanadan oldin bo‘lishi mumkin emas.')
            if not dismiss_errors:
                _dismiss(emp, wp, contract, ddate, odate, dismiss_form)
                messages.success(
                    request,
                    'Xodim ishdan bo‘shatildi. Kartochka Arxiv kartochkalarga o‘tkazildi; ish o‘rni vakant.',
                )
                return redirect('hr_archive')
        elif action == 'upload':
            active_tab = 'docs'
            upload = request.FILES.get('file')
            title = (request.POST.get('title') or '').strip()
            if not upload:
                errors.append('Faylni tanlang.')
            else:
                ext = os.path.splitext(upload.name)[1].lower()
                if ext not in ALLOWED_UPLOADS:
                    errors.append('Fayl turi qo‘llab-quvvatlanmaydi (PDF, Word, Excel, rasm, matn).')
                elif upload.size > MAX_UPLOAD:
                    errors.append('Fayl hajmi 10 MB dan oshmasligi kerak.')
            if not errors:
                EmployeeDocument.objects.create(
                    employee=emp,
                    kind=EmployeeDocument.KIND_UPLOAD,
                    title=title or upload.name,
                    file=upload,
                    doc_date=date.today(),
                    status='Yuklangan',
                )
                messages.success(request, 'Hujjat yuklandi.')
                return redirect(reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')

    docs = emp.documents.all()
    status_labels = {
        'sent': 'Xodimga imzo uchun yuborilgan',
        'signed': 'Imzolangan',
        'active': 'Amalda',
        'terminated': 'Bekor qilingan',
    }
    contract_doc = docs.filter(kind=EmployeeDocument.KIND_CONTRACT).first()
    return render(
        request,
        'hr/employee_card.html',
        {
            'emp': emp,
            'wp': wp,
            'contract': contract,
            'f': form,
            'errors': errors,
            'editable': editable,
            'docs': docs,
            'contract_doc': contract_doc,
            'contract_status_label': status_labels.get(getattr(contract, 'status', ''), getattr(contract, 'status', '')),
            'contract_form_title': T.CONTRACT_TITLES.get(getattr(contract, 'form_type', None) or 0, ''),
            'departments': Department.objects.exclude(is_none=True),
            'hours_modes': T.HOURS_MODES,
            'dismiss_reasons': T.DISMISSAL_REASONS,
            'dismiss_form': dismiss_form,
            'dismiss_errors': dismiss_errors,
            'open_dismiss': open_dismiss,
            'active_tab': active_tab,
            'hr_mode': 'cards',
        },
    )


def _dismiss(emp, wp, contract, ddate, odate, form):
    emp.status = Employee.STATUS_DISMISSED
    emp.dismissed_at = ddate
    emp.dismissal_reason = form['reason']
    emp.dismissal_order_number = form['order_number']
    emp.dismissal_order_date = odate
    emp.save()
    if contract:
        contract.status = 'terminated'
        contract.end_date = ddate
        contract.save(update_fields=['status', 'end_date'])
    wp.status = Workplace.STATUS_VACANT
    wp.save(update_fields=['status'])
    HrOrder.objects.create(
        number=form['order_number'],
        date=odate,
        employee_name=emp.full_name,
        order_type='Ishdan bo‘shatish',
        status='Yuborilgan',
        workplace=wp,
    )
    add_document(
        emp,
        EmployeeDocument.KIND_ORDER_DISMISS,
        f'Ishdan bo‘shatish buyrug‘i № {form["order_number"]}',
        build_dismiss_order_blocks(
            org=org_profile(),
            number=form['order_number'],
            order_date=format_date(odate),
            city='Toshkent shahri',
            employee=emp,
            workplace=wp,
            dismissed_at=format_date(ddate),
            reason=form['reason'],
        ),
        number=form['order_number'],
        doc_date=odate,
        status='Imzolangan',
    )


@require_safe
def document_download(request, doc_id):
    doc = get_object_or_404(EmployeeDocument.objects.select_related('employee'), pk=doc_id)
    want_signed = request.GET.get('signed') == '1'
    if doc.file and (want_signed or not doc.is_generated):
        try:
            handle = doc.file.open('rb')
        except FileNotFoundError:
            raise Http404('Fayl topilmadi')
        return FileResponse(handle, as_attachment=True, filename=os.path.basename(doc.file.name))
    qr = None
    if doc.kind in (EmployeeDocument.KIND_ORDER_HIRE, EmployeeDocument.KIND_ORDER_DISMISS):
        qr = verify_url(request, doc)
    pdf = render_pdf(doc.title, doc.blocks, qr_url=qr, footer=f'FinAccount.uz — {doc.title}')
    resp = HttpResponse(pdf, content_type='application/pdf')
    safe = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in (doc.number or f'doc{doc.pk}'))
    resp['Content-Disposition'] = f'attachment; filename="{doc.kind}_{safe}.pdf"'
    return resp


@require_safe
def document_view(request, doc_id):
    """HTML view of a generated document (opens without downloading)."""
    doc = get_object_or_404(EmployeeDocument.objects.select_related('employee'), pk=doc_id)
    if doc.file and not doc.is_generated:
        return redirect('hr_document_download', doc_id=doc.pk)
    qr = None
    if doc.kind in (EmployeeDocument.KIND_ORDER_HIRE, EmployeeDocument.KIND_ORDER_DISMISS):
        qr = verify_url(request, doc)
    return render(
        request,
        'hr/document_view.html',
        {'doc': doc, 'emp': doc.employee, 'qr_url': qr, 'hr_mode': 'cards'},
    )


@require_http_methods(['POST'])
def document_delete(request, doc_id):
    doc = get_object_or_404(EmployeeDocument, pk=doc_id)
    emp_id = doc.employee_id
    if doc.kind != EmployeeDocument.KIND_UPLOAD:
        messages.error(request, 'Avtomatik shakllangan hujjatni o‘chirib bo‘lmaydi.')
    else:
        if doc.file:
            doc.file.delete(save=False)
        doc.delete()
        messages.success(request, 'Hujjat o‘chirildi.')
    return redirect(reverse('hr_employee_card', args=[emp_id]) + '?tab=docs')


@require_safe
def document_verify(request, token):
    doc = get_object_or_404(EmployeeDocument.objects.select_related('employee__workplace__department'), token=token)
    return render(request, 'hr/document_verify.html', {'doc': doc, 'org': org_profile()})


@require_safe
def employee_archive(request):
    """All dismissed cards move here immediately (HR3 T5)."""
    demo_seed(request)
    employees = (
        Employee.objects.filter(status=Employee.STATUS_DISMISSED)
        .select_related('workplace__department')
        .order_by('-dismissed_at', '-id')
    )
    return render(
        request,
        'hr/archive.html',
        {'employees': employees, 'hr_mode': 'archive'},
    )


@require_http_methods(['POST'])
def document_signed_upload(request, doc_id):
    """Attach the signed paper scan (PDF, max 10 MB) to a generated contract or order."""
    doc = get_object_or_404(EmployeeDocument.objects.select_related('employee'), pk=doc_id)
    emp = doc.employee
    blocked = guest_stop(request, reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')
    if blocked:
        return blocked
    upload = request.FILES.get('file')
    if not doc.is_generated:
        messages.error(request, 'Imzolangan nusxa faqat shartnoma yoki buyruq qatoriga yuklanadi.')
    elif not upload:
        messages.error(request, 'Faylni tanlang.')
    elif os.path.splitext(upload.name)[1].lower() != '.pdf':
        messages.error(request, 'Imzolangan nusxa PDF bo‘lishi kerak.')
    elif upload.size > MAX_UPLOAD:
        messages.error(request, 'Fayl hajmi 10 MB dan oshmasligi kerak.')
    else:
        if doc.file:
            doc.file.delete(save=False)
        doc.file = upload
        doc.status = 'Imzolangan'
        doc.save(update_fields=['file', 'status'])
        messages.success(request, 'Imzolangan nusxa yuklandi.')
    return redirect(reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')


@require_http_methods(['POST'])
def document_sign(request, doc_id):
    """Mark an electronic contract as signed by the employee.

    Until the my.mehnat.uz signing API is connected, HR confirms the employee's signature here.
    """
    doc = get_object_or_404(EmployeeDocument.objects.select_related('employee'), pk=doc_id)
    emp = doc.employee
    blocked = guest_stop(request, reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')
    if blocked:
        return blocked
    if doc.kind != EmployeeDocument.KIND_CONTRACT or not emp.is_active:
        messages.error(request, 'Bu hujjatni imzolangan deb belgilab bo‘lmaydi.')
    elif doc.status == 'Imzolangan':
        messages.info(request, 'Shartnoma allaqachon imzolangan.')
    else:
        doc.status = 'Imzolangan'
        doc.save(update_fields=['status'])
        contract = emp.current_contract
        if contract and contract.status == 'sent':
            contract.status = 'signed'
            contract.save(update_fields=['status'])
        messages.success(request, 'Shartnoma imzolangan deb belgilandi.')
    return redirect(reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')
