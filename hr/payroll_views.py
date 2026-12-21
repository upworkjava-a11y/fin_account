"""Maosh hisoblash / tabel views (HR5).

All numbers shown here come from :mod:`hr.payroll_calc`; the POST handlers only store the
*manual* inputs (``PayrollRow.values``) and the month snapshot.
"""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from django.conf import settings

from . import payroll_archive, payroll_calc as calc
from .access import demo_seed, guest_stop
from .models import (
    Department,
    Employee,
    EmployeeMonthSnapshot,
    PayrollAudit,
    PayrollMonthCalendar,
    PayrollPeriod,
    PayrollRow,
)
from .payroll import (
    MONTH_NAMES_UZ,
    SECTIONS,
    calendar_grid,
    calendar_stats,
    live_years,
    money,
)
from .payroll_excel import (
    build_full_workbook,
    build_section_workbook,
    excel_response,
    import_full,
    import_section,
)
from .payroll_forms import save_section

SUMMARY_TOTAL_KEYS = [
    'opening_company', 'opening_employee', 'tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'advance', 'jami',
    'jshds', 'inps', 'deduct', 'net', 'close_company', 'close_employee', 'paid', 'yait',
]

TEMPLATES = {
    'summary': 'hr/payroll/summary.html',
    'employee': 'hr/payroll/employee.html',
    'calendar': 'hr/payroll/calendar.html',
    'tabel': 'hr/payroll/tabel.html',
    'leave': 'hr/payroll/leave.html',
    'sick': 'hr/payroll/sick.html',
    'trip': 'hr/payroll/trip.html',
    'bonus': 'hr/payroll/bonus.html',
    'aid': 'hr/payroll/aid.html',
    'tax': 'hr/payroll/tax.html',
    'deduct': 'hr/payroll/deduct.html',
    'jshds': 'hr/payroll/jshds.html',
}

ATTACH_SECTIONS = {'sick', 'trip'}


def _url(year, month, section, q='', dept_raw=''):
    url = f"{reverse('hr_payroll')}?year={year}&month={month}&section={section}"
    if q:
        url += f'&q={q}'
    if dept_raw:
        url += f'&dept={dept_raw}'
    return url


def _period(request):
    today = date.today()
    years = live_years(today)
    year_raw = request.GET.get('year') or request.POST.get('year') or str(today.year)
    archive_mode = year_raw == 'archive'
    if archive_mode:
        year, month = years[0], today.month
    else:
        try:
            year = int(year_raw)
        except (TypeError, ValueError):
            year = today.year
        if year not in years:
            year = today.year
        try:
            month = int(request.GET.get('month') or request.POST.get('month') or today.month)
        except (TypeError, ValueError):
            month = today.month
        month = max(1, min(12, month))
    section = (request.GET.get('section') or request.POST.get('section') or 'summary').strip()
    if section not in {s[0] for s in SECTIONS}:
        section = 'summary'
    return year, month, section, archive_mode, years


def _filters(request):
    q = (request.GET.get('q') or request.POST.get('q') or '').strip()
    dept_raw = request.GET.get('dept') or request.POST.get('dept') or ''
    try:
        dept_id = int(dept_raw) if dept_raw else None
    except ValueError:
        dept_id, dept_raw = None, ''
    return q, dept_raw, dept_id


def _chrome(request, year, month, section, archive_mode, years, **extra):
    q, _, dept_id = _filters(request)
    statuses = calc.month_statuses(year) if not archive_mode else {}
    return {
        'hr_mode': 'payroll',
        'year': year,
        'month': month,
        'month_name': MONTH_NAMES_UZ[month],
        'section': section,
        'sections': SECTIONS,
        'archive_mode': archive_mode,
        'years': years,
        'months': [(m, name, statuses.get(m, '')) for m, name in enumerate(MONTH_NAMES_UZ[1:], start=1)],
        'status_labels': calc.MONTH_STATUS_LABELS,
        'q': q,
        'dept_id': dept_id,
        'departments': Department.objects.exclude(is_none=True),
        **extra,
    }


def _actor(request) -> str:
    profile = request.session.get(settings.SESSION_PROFILE_KEY) or {}
    return str(profile.get('company') or profile.get('pinfl') or 'user')[:120]


def _can_unapprove(request) -> bool:
    return bool(request.session.get(settings.SESSION_ADMIN_KEY) or request.session.get(settings.SESSION_ERI_KEY))


def _zip_lines(*lists):
    n = max([len(x) for x in lists] + [1])
    out = []
    for i in range(n):
        ln = {'i': i}
        for k, lst in enumerate(lists):
            ln['abc'[k]] = lst[i] if i < len(lst) else None
        out.append(ln)
    return out


def _item(section, res):
    if section == 'sick':
        lines = _zip_lines(res['sick']['lines'])
    elif section == 'trip':
        lines = _zip_lines(res['trip']['lines'])
    elif section == 'aid':
        lines = _zip_lines(res['aid']['lines'], res['aid']['adv_lines'])
    elif section == 'tax':
        lines = _zip_lines(res['tax']['jshds_priv'], res['tax']['yait_priv'])
    elif section == 'deduct':
        lines = _zip_lines(res['deduct']['mandatory'], res['deduct']['by_app'])
    else:
        lines = [{'i': 0}]
    return {'id': res['emp_id'], 'r': res, 'snap': res['snap'], 'lines': lines, 'n': len(lines)}


def _sum_summary(items):
    totals = {k: Decimal('0') for k in SUMMARY_TOTAL_KEYS}
    for it in items:
        for k in SUMMARY_TOTAL_KEYS:
            totals[k] += it['r']['summary'][k]
    return totals


@require_http_methods(['GET', 'POST'])
def payroll(request):
    demo_seed(request)
    year, month, section, archive_mode, years = _period(request)

    if archive_mode:
        ctx = _chrome(
            request, year, month, section, archive_mode, years,
            archives=payroll_archive.archive_listing(),
            archive_before=min(years),
        )
        return render(request, 'hr/payroll/archive.html', ctx)

    q, dept_raw, dept_id = _filters(request)
    locked = calc.is_locked(year, month)

    if request.method == 'POST':
        response = _handle_post(request, year, month, section, q, dept_raw, dept_id, locked)
        if response is not None:
            return response

    # ---- GET: compute and render -----------------------------------------------------------
    results = calc.compute_month(year, month)
    roster_ids = [e.id for e in calc.roster(year, month, q, dept_id)]
    results = {k: results[k] for k in roster_ids if k in results}
    items = [_item(section, r) for r in results.values()]
    items.sort(key=lambda it: ((it['snap'].tabel_number or it['r']['info']['tabel_number'] or 10**9), it['snap'].full_name))

    cal = PayrollMonthCalendar.objects.filter(year=year, month=month).first()
    stats = calendar_stats(year, month, cal)
    status = calc.month_statuses(year)[month]
    ctx = _chrome(
        request, year, month, section, archive_mode, years,
        stats=stats,
        cal=cal,
        locked=locked,
        dis='disabled' if locked else '',
        month_status=status,
        month_status_label=calc.MONTH_STATUS_LABELS[status],
        no_work=bool(cal and cal.no_work),
        can_unapprove=_can_unapprove(request),
        confirm_url=_url(year, month, 'summary', q, dept_raw) + '&confirm=1',
        lined=items,
        total_count=len(items),
        aid_types=calc.AID_TYPES,
        aid_bases=calc.AID_BASES,
        aid_methods=calc.AID_METHODS,
        advance_types=calc.ADVANCE_TYPES,
        bonus_bases=calc.BONUS_BASES,
        ustama_fields=calc.USTAMA_FIELDS,
        mukofot_fields=calc.MUKOFOT_FIELDS,
        sick_privileges=calc.SICK_PRIVILEGES,
        mandatory_types=calc.MANDATORY_DEDUCT_TYPES,
        application_types=calc.APPLICATION_DEDUCT_TYPES,
        work_choices=EmployeeMonthSnapshot.WORK_CHOICES,
        week_choices=EmployeeMonthSnapshot.WEEK_CHOICES,
    )

    if section == 'calendar':
        grid = calendar_grid(year, month, cal)
        ctx.update({'total_count': 0, 'cal_grid': grid, 'stats': grid['stats']})

    if section == 'summary':
        ctx['totals'] = _sum_summary(items)
        if request.GET.get('confirm') == '1':
            whole = calc.compute_month(year, month)
            errors, warns = calc.validate_month(whole)
            if not whole:
                errors.append('Oyda xodimlar yo‘q.')
            if month_status_is_future(status):
                errors.append('Muddati kelmagan oyni tasdiqlab bo‘lmaydi.')
            ctx.update(
                {
                    'confirm': True,
                    'confirm_errors': errors,
                    'confirm_warnings': warns,
                    'confirm_totals': _sum_summary([_item('summary', r) for r in whole.values()]),
                }
            )
        ctx['audit'] = PayrollAudit.objects.filter(year=year, month=month)[:5]

    if section == 'jshds':
        max_priv = max([len(it['r']['jshds']['privileges']) for it in items] + [0])
        for it in items:
            privs = list(it['r']['jshds']['privileges'])
            it['priv_cells'] = privs + [None] * (max_priv - len(privs))
        ctx['priv_slots'] = list(range(1, max_priv + 1))
        ctx['max_priv'] = max_priv

    if section in ATTACH_SECTIONS:
        atts = {
            r.employee_id: r
            for r in PayrollRow.objects.filter(year=year, month=month, section=section).exclude(attachment='')
        }
        for it in items:
            it['att'] = atts.get(it['id'])

    if section == 'employee':
        ctx['staj_note'] = 'Sug‘urta staji = ishga kirgunga qadar staj + shu korxonadagi oylar.'

    return render(request, TEMPLATES[section], ctx)


def month_status_is_future(status: str) -> bool:
    return status == 'future'


# ---- POST ------------------------------------------------------------------------------------


def _handle_post(request, year, month, section, q, dept_raw, dept_id, locked):
    action = request.POST.get('action')
    here = _url(year, month, section, q, dept_raw)

    read_only = {'template', 'export'}
    if action not in read_only:
        blocked = guest_stop(request, here)
        if blocked:
            return blocked
        if locked and action != 'unapprove':
            messages.error(request, 'Oy tasdiqlangan: o‘zgartirish mumkin emas. Avval tasdiqlashni bekor qiling.')
            return redirect(here)

    if action == 'save_calendar':
        cal, _ = PayrollMonthCalendar.objects.get_or_create(year=year, month=month)
        days5 = [int(x) for x in request.POST.getlist('extra_day_5') if str(x).isdigit()]
        days6 = [int(x) for x in request.POST.getlist('extra_day_6') if str(x).isdigit()]
        if not days5 and not days6 and 'extra_rest_5' in request.POST:
            try:
                cal.extra_rest_5 = max(0, int(request.POST.get('extra_rest_5') or 0))
                cal.extra_rest_6 = max(0, int(request.POST.get('extra_rest_6') or 0))
            except ValueError:
                messages.error(request, 'Qo‘shimcha dam olish kunlari soni noto‘g‘ri.')
                return redirect(here)
        else:
            cal.extra_days_5 = days5
            cal.extra_days_6 = days6
            cal.sync_extra_counts()
        cal.no_work = bool(request.POST.get('no_work'))
        cal.save()
        messages.success(request, 'Kalendar saqlandi.')
        return redirect(here)

    if action == 'save_snapshot':
        return _save_snapshots(request, year, month, here)

    if action == 'save_rows':
        sec = request.POST.get('section') or section
        emp_ids = [e.id for e in calc.roster(year, month)]
        touched = save_section(sec, request.POST, emp_ids, year, month)
        attached = _save_attachments(request, sec, emp_ids, year, month) if sec in ATTACH_SECTIONS else 0
        msg = f'Ma’lumotlar saqlandi ({touched} ta xodim).'
        if attached:
            msg += f' {attached} ta PDF biriktirildi.'
        messages.success(request, msg)
        return redirect(_url(year, month, sec, q, dept_raw))

    if action == 'clear_attachment':
        sec = request.POST.get('section') or section
        row = PayrollRow.objects.filter(pk=request.POST.get('row_id'), year=year, month=month, section=sec).first()
        if row and row.attachment:
            row.attachment.delete(save=False)
            row.attachment = ''
            row.save(update_fields=['attachment'])
            messages.success(request, 'PDF olib tashlandi.')
        return redirect(_url(year, month, sec, q, dept_raw))

    if action == 'template':
        if section == 'calendar':
            messages.error(request, 'Kalendar uchun Excel shablon yo‘q.')
            return redirect(here)
        ids = [e.id for e in calc.roster(year, month, q, dept_id)]
        if section == 'summary':
            content = build_full_workbook(year, month, with_data=False)
            return excel_response(content, f'shablon_{year}_{month:02d}.xlsx')
        content = build_section_workbook(section, year, month, with_data=False, emp_ids=ids)
        return excel_response(content, f'shablon_{section}_{year}_{month:02d}.xlsx')

    if action == 'export':
        ids = [e.id for e in calc.roster(year, month, q, dept_id)]
        if section == 'summary':
            content = build_full_workbook(year, month, with_data=True)
            return excel_response(content, f'FinAccount_{year}_{month:02d}.xlsx')
        content = build_section_workbook(section, year, month, with_data=True, emp_ids=ids)
        return excel_response(content, f'export_{section}_{year}_{month:02d}.xlsx')

    if action == 'import':
        upload = request.FILES.get('excel_file')
        if not upload:
            messages.error(request, 'Excel faylini tanlang (.xlsx).')
            return redirect(here)
        if section == 'jshds':
            messages.error(request, 'JShDS forma avtomatik to‘ldiriladi — import mavjud emas.')
            return redirect(here)
        only_valid = bool(request.POST.get('only_valid'))
        if section == 'summary':
            updated, errs = import_full(upload, year, month, only_valid=only_valid)
        else:
            updated, errs = import_section(section, upload, year, month, only_valid=only_valid)
        if errs:
            for err in errs[:12]:
                messages.error(request, err)
            if len(errs) > 12:
                messages.error(request, f'… va yana {len(errs) - 12} ta xato.')
        if updated:
            messages.success(request, f'Import: {updated} ta qator yangilandi.')
        elif not errs:
            messages.warning(request, 'Import: o‘zgarish yo‘q (JShShIR mos kelmadi).')
        return redirect(here)

    if action == 'approve':
        status = calc.month_statuses(year)[month]
        if status == 'future':
            messages.error(request, 'Muddati kelmagan oyni tasdiqlab bo‘lmaydi.')
            return redirect(here)
        results = calc.compute_month(year, month)
        errors, _warns = calc.validate_month(results)
        if not results:
            errors.append('Oyda xodimlar yo‘q.')
        if errors:
            messages.error(request, 'Tasdiqlash mumkin emas — xatolarni tuzating.')
            return redirect(here + '&confirm=1')
        with transaction.atomic():
            # Freeze the 12-month averages into the snapshots (Xodim ma'lumoti) at approval.
            for res in results.values():
                snap = res['snap']
                snap.avg_monthly = res['info']['avg_monthly']
                snap.avg_daily = res['info']['avg_daily']
                snap.save(update_fields=['avg_monthly', 'avg_daily'])
            period, _ = PayrollPeriod.objects.get_or_create(year=year, month=month)
            period.approved = True
            period.approved_at = timezone.now()
            period.approved_by = _actor(request)
            period.save()
            PayrollAudit.objects.create(year=year, month=month, action='approve', by=_actor(request))
        messages.success(request, f'{MONTH_NAMES_UZ[month]} {year} tasdiqlandi.')
        return redirect(_url(year, month, 'summary', q, dept_raw))

    if action == 'unapprove':
        if not _can_unapprove(request):
            messages.error(request, 'Tasdiqlashni bekor qilish uchun ruxsat yo‘q.')
            return redirect(here)
        reason = (request.POST.get('reason') or '').strip()
        if not reason:
            messages.error(request, 'Bekor qilish sababini kiriting.')
            return redirect(here)
        with transaction.atomic():
            PayrollPeriod.objects.filter(year=year, month=month).update(approved=False, approved_at=None, approved_by='')
            PayrollAudit.objects.create(year=year, month=month, action='unapprove', by=_actor(request), reason=reason)
        messages.success(request, 'Tasdiqlash bekor qilindi.')
        return redirect(_url(year, month, 'summary', q, dept_raw))

    return None


def _save_snapshots(request, year, month, here):
    calc.ensure_snapshots(year, month)
    errors = 0
    for snap in EmployeeMonthSnapshot.objects.filter(year=year, month=month).select_related('employee'):
        prefix = f'snap_{snap.pk}_'
        if prefix + 'work_type' not in request.POST and prefix + 'salary' not in request.POST:
            continue
        wt = request.POST.get(prefix + 'work_type')
        wd = request.POST.get(prefix + 'week_days')
        if wt in dict(EmployeeMonthSnapshot.WORK_CHOICES):
            snap.work_type = wt
        if wd in dict(EmployeeMonthSnapshot.WEEK_CHOICES):
            snap.week_days = wd
        if snap.work_type != EmployeeMonthSnapshot.WORK_TIME:
            snap.week_days = EmployeeMonthSnapshot.WEEK_5
        if prefix + 'salary' in request.POST:
            snap.salary_amount = money(request.POST.get(prefix + 'salary'))
        if prefix + 'insurance' in request.POST:
            try:
                snap.insurance_tenure_months = max(0, int(request.POST.get(prefix + 'insurance') or 0))
            except ValueError:
                pass
        tabel_raw = (request.POST.get(prefix + 'tabel') or '').strip()
        if tabel_raw:
            if not tabel_raw.isdigit() or int(tabel_raw) < 1:
                messages.error(request, f'{snap.full_name}: tabel raqami musbat butun son bo‘lishi kerak.')
                errors += 1
            elif Employee.objects.filter(tabel_number=int(tabel_raw)).exclude(pk=snap.employee_id).exists():
                messages.error(request, f'{snap.full_name}: {tabel_raw}-tabel raqami band.')
                errors += 1
            else:
                number = int(tabel_raw)
                emp = snap.employee
                if emp.tabel_number != number:
                    emp.tabel_number = number
                    try:
                        emp.save(update_fields=['tabel_number'])
                    except IntegrityError:
                        errors += 1
                        continue
                snap.tabel_number = number
        snap.save()
    if not errors:
        messages.success(request, 'Xodim ma’lumoti saqlandi.')
    return redirect(here)


def _save_attachments(request, section, emp_ids, year, month) -> int:
    attached = 0
    allowed = set(emp_ids)
    for key, upload in request.FILES.items():
        if not (key.startswith('e') and key.endswith('__attachment')):
            continue
        try:
            emp_id = int(key[1:].split('__', 1)[0])
        except ValueError:
            continue
        if emp_id not in allowed:
            continue
        name = (upload.name or '').lower()
        if not name.endswith('.pdf'):
            messages.error(request, 'Faqat PDF biriktiriladi.')
            continue
        if upload.size > 10 * 1024 * 1024:
            messages.error(request, 'PDF 10 MB dan oshmasin.')
            continue
        row, _ = PayrollRow.objects.get_or_create(year=year, month=month, section=section, employee_id=emp_id)
        if row.attachment:
            row.attachment.delete(save=False)
        row.attachment = upload
        row.save(update_fields=['attachment'])
        attached += 1
    return attached


# ---- downloads -------------------------------------------------------------------------------


@require_safe
def payroll_archive_month(request, year, month):
    if year >= min(live_years()) or not 1 <= month <= 12:
        raise Http404('Arxivda bunday oy yo‘q')
    if (year, month) not in payroll_archive.archive_months(year):
        raise Http404('Bu oy uchun ma’lumot yo‘q')
    content = payroll_archive.build_month_xlsx(year, month)
    return excel_response(content, f'FinAccount_{year}_{MONTH_NAMES_UZ[month]}.xlsx')


@require_safe
def payroll_archive_zip(request, year):
    if year >= min(live_years()):
        raise Http404('Arxivda bunday yil yo‘q')
    content = payroll_archive.build_year_zip(year)
    if content is None:
        raise Http404('Bu yil uchun ma’lumot yo‘q')
    resp = HttpResponse(content, content_type='application/zip')
    resp['Content-Disposition'] = f'attachment; filename="FinAccount_{year}.zip"'
    return resp


@require_safe
def payroll_attachment(request, pk, mode='download'):
    """Download or inline-view a PDF attached to a payroll row (sick sheet / trip document)."""
    demo_seed(request)
    row = get_object_or_404(PayrollRow.objects.select_related('employee'), pk=pk)
    if not row.attachment:
        raise Http404('Fayl biriktirilmagan')
    try:
        handle = row.attachment.open('rb')
    except FileNotFoundError:
        raise Http404('Fayl topilmadi')
    filename = os.path.basename(row.attachment.name) or 'hujjat.pdf'
    as_attachment = mode != 'view'
    resp = FileResponse(handle, as_attachment=as_attachment, filename=filename, content_type='application/pdf')
    if not as_attachment:
        resp['Content-Disposition'] = f'inline; filename="{filename}"'
    return resp
