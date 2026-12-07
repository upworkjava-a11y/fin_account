"""Maosh hisoblash / tabel views (HR3)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import os

from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from .models import (
    Department,
    EmployeeMonthSnapshot,
    PayrollArchiveFile,
    PayrollMonthCalendar,
    PayrollRow,
    ensure_hr_seed,
)
from .payroll import (
    AID_BASES,
    AID_METHODS,
    AID_TYPES,
    ADVANCE_TYPES,
    BONUS_CALC_BASES,
    MONTH_NAMES_UZ,
    SECTIONS,
    active_employees,
    calendar_grid,
    calendar_stats,
    ensure_payroll_rows,
    live_years,
    money,
)
from .payroll_excel import build_workbook, excel_response, import_workbook


def _period(request):
    today = date.today()
    years = live_years(today)
    year_raw = request.GET.get('year') or request.POST.get('year') or str(today.year)
    archive_mode = year_raw == 'archive'
    if archive_mode:
        year = years[0]
        month = today.month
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


def _chrome(request, year, month, section, archive_mode, years, **extra):
    q = (request.GET.get('q') or '').strip()
    dept_raw = request.GET.get('dept') or ''
    try:
        dept_id = int(dept_raw) if dept_raw else None
    except ValueError:
        dept_id = None
    return {
        'hr_mode': 'payroll',
        'year': year,
        'month': month,
        'month_name': MONTH_NAMES_UZ[month],
        'section': section,
        'sections': SECTIONS,
        'archive_mode': archive_mode,
        'years': years,
        'months': list(enumerate(MONTH_NAMES_UZ[1:], start=1)),
        'q': q,
        'dept_id': dept_id,
        'departments': Department.objects.exclude(is_none=True),
        **extra,
    }


@require_http_methods(['GET', 'POST'])
def payroll(request):
    ensure_hr_seed()
    year, month, section, archive_mode, years = _period(request)

    if archive_mode:
        archives = {}
        for f in PayrollArchiveFile.objects.all():
            archives.setdefault(f.year, {'months': [], 'zip': None})
            if f.month is None:
                archives[f.year]['zip'] = f
            else:
                archives[f.year]['months'].append(f)
        for y in archives:
            archives[y]['months'].sort(key=lambda x: x.month or 0)
        ctx = _chrome(
            request,
            year,
            month,
            section,
            archive_mode,
            years,
            archives=sorted(archives.items(), key=lambda x: -x[0]),
        )
        return render(request, 'hr/payroll/archive.html', ctx)

    ensure_payroll_rows(year, month)
    q = (request.GET.get('q') or '').strip()
    dept_raw = request.GET.get('dept') or ''
    try:
        dept_id = int(dept_raw) if dept_raw else None
    except ValueError:
        dept_id = None

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'save_calendar':
            cal, _ = PayrollMonthCalendar.objects.get_or_create(year=year, month=month)
            days5 = [int(x) for x in request.POST.getlist('extra_day_5') if str(x).isdigit()]
            days6 = [int(x) for x in request.POST.getlist('extra_day_6') if str(x).isdigit()]
            # Fallback: numeric counts if no day checkboxes posted (legacy form)
            if not days5 and not days6 and 'extra_rest_5' in request.POST:
                try:
                    cal.extra_rest_5 = max(0, int(request.POST.get('extra_rest_5') or 0))
                    cal.extra_rest_6 = max(0, int(request.POST.get('extra_rest_6') or 0))
                except ValueError:
                    messages.error(request, 'Qo‘shimcha dam olish kunlari soni noto‘g‘ri.')
                    return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section=calendar")
            else:
                cal.extra_days_5 = days5
                cal.extra_days_6 = days6
                cal.sync_extra_counts()
            cal.save()
            messages.success(request, 'Kalendar saqlandi.')
            return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section=calendar")
        if action == 'save_snapshot':
            for snap in EmployeeMonthSnapshot.objects.filter(year=year, month=month):
                prefix = f'snap_{snap.pk}_'
                wt = request.POST.get(prefix + 'work_type')
                wd = request.POST.get(prefix + 'week_days')
                if wt in dict(EmployeeMonthSnapshot.WORK_CHOICES):
                    snap.work_type = wt
                if wd in dict(EmployeeMonthSnapshot.WEEK_CHOICES):
                    snap.week_days = wd
                try:
                    snap.salary_amount = money(request.POST.get(prefix + 'salary'))
                    snap.avg_monthly = money(request.POST.get(prefix + 'avg_monthly') or snap.salary_amount)
                    snap.avg_daily = money(request.POST.get(prefix + 'avg_daily'))
                    snap.insurance_tenure_months = int(request.POST.get(prefix + 'insurance') or snap.insurance_tenure_months)
                except Exception:
                    pass
                snap.save()
            messages.success(request, 'Xodim ma’lumoti saqlandi.')
            return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section=employee&q={q}&dept={dept_raw}")
        if action == 'save_rows':
            sec = request.POST.get('section') or section
            attached = 0
            for row in PayrollRow.objects.filter(year=year, month=month, section=sec):
                prefix = f'row_{row.pk}_'
                vals = dict(row.values or {})
                for key, raw in request.POST.items():
                    if key.startswith(prefix):
                        vals[key[len(prefix) :]] = raw
                # rebuild deduct items if present
                if sec == PayrollRow.SECTION_DEDUCT:
                    items = []
                    i = 1
                    while True:
                        t = request.POST.get(f'{prefix}d{i}_type')
                        if t is None:
                            break
                        items.append(
                            {
                                'type': t,
                                'basis': request.POST.get(f'{prefix}d{i}_basis', ''),
                                'pct': request.POST.get(f'{prefix}d{i}_pct', '0'),
                                'sum': request.POST.get(f'{prefix}d{i}_sum', '0'),
                            }
                        )
                        i += 1
                    vals['items'] = items
                    vals['total'] = str(sum(money(it['sum']) for it in items))
                row.values = vals
                update_fields = ['values']
                upload = request.FILES.get(f'{prefix}attachment')
                if upload:
                    name = (upload.name or '').lower()
                    if not name.endswith('.pdf'):
                        messages.error(request, f'{row.employee.full_name}: faqat PDF biriktiriladi.')
                    elif upload.size > 10 * 1024 * 1024:
                        messages.error(request, f'{row.employee.full_name}: PDF 10 MB dan oshmasin.')
                    else:
                        if row.attachment:
                            row.attachment.delete(save=False)
                        row.attachment = upload
                        update_fields.append('attachment')
                        attached += 1
                row.save(update_fields=update_fields)
            msg = 'Ma’lumotlar saqlandi.'
            if attached:
                msg += f' {attached} ta PDF biriktirildi.'
            messages.success(request, msg)
            return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section={sec}&q={q}&dept={dept_raw}")
        if action == 'clear_attachment':
            row_id = request.POST.get('row_id')
            sec = request.POST.get('section') or section
            row = PayrollRow.objects.filter(pk=row_id, year=year, month=month, section=sec).first()
            if row and row.attachment:
                row.attachment.delete(save=False)
                row.attachment = ''
                row.save(update_fields=['attachment'])
                messages.success(request, 'PDF olib tashlandi.')
            return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section={sec}")
        if action == 'template':
            if section == 'calendar':
                messages.error(request, 'Kalendar uchun Excel shablon yo‘q.')
                return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section=calendar")
            content = build_workbook(section, with_data=False, year=year, month=month)
            return excel_response(content, f'shablon_{section}_{year}_{month:02d}.xlsx')
        if action == 'export':
            content = build_workbook(
                section,
                with_data=True,
                year=year,
                month=month,
                emp_ids=list(active_employees(q, dept_id).values_list('id', flat=True)),
            )
            return excel_response(content, f'export_{section}_{year}_{month:02d}.xlsx')
        if action == 'import':
            upload = request.FILES.get('excel_file')
            if not upload:
                messages.error(request, 'Excel faylini tanlang (.xlsx).')
            else:
                updated, errs = import_workbook(section, upload, year, month)
                if updated:
                    messages.success(request, f'Import: {updated} ta qator yangilandi.')
                for err in errs[:8]:
                    messages.error(request, err)
                if not updated and not errs:
                    messages.warning(request, 'Import: o‘zgarish yo‘q (JShShIR mos kelmadi).')
            return redirect(f"{reverse('hr_payroll')}?year={year}&month={month}&section={section}&q={q}&dept={dept_raw}")

    cal = PayrollMonthCalendar.objects.filter(year=year, month=month).first()
    stats = calendar_stats(year, month, cal)
    employees = list(active_employees(q, dept_id))
    emp_ids = [e.id for e in employees]

    ctx = _chrome(request, year, month, section, archive_mode, years, stats=stats, cal=cal)

    if section == 'employee':
        snaps = EmployeeMonthSnapshot.objects.filter(year=year, month=month, employee_id__in=emp_ids)
        ctx.update(
            {
                'rows': snaps,
                'work_choices': EmployeeMonthSnapshot.WORK_CHOICES,
                'week_choices': EmployeeMonthSnapshot.WEEK_CHOICES,
                'total_count': snaps.count(),
            }
        )
        return render(request, 'hr/payroll/employee.html', ctx)

    if section == 'calendar':
        grid = calendar_grid(year, month, cal)
        ctx.update({'total_count': 0, 'cal_grid': grid, 'stats': grid['stats']})
        return render(request, 'hr/payroll/calendar.html', ctx)

    section_key = {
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
    }.get(section, PayrollRow.SECTION_SUMMARY)

    rows = (
        PayrollRow.objects.filter(year=year, month=month, section=section_key, employee_id__in=emp_ids)
        .select_related('employee__workplace__department')
    )
    # Attach snapshot for identity columns
    snap_map = {
        s.employee_id: s
        for s in EmployeeMonthSnapshot.objects.filter(year=year, month=month, employee_id__in=emp_ids)
    }
    lined = []
    totals = {}
    for r in rows:
        snap = snap_map.get(r.employee_id)
        vals = dict(r.values or {})
        if section_key == PayrollRow.SECTION_BONUS:
            if not vals.get('ustama_base'):
                vals['ustama_base'] = vals.get('base') or BONUS_CALC_BASES[0]
            if not vals.get('mukofot_base'):
                vals['mukofot_base'] = vals.get('base') or BONUS_CALC_BASES[0]
        lined.append({'row': r, 'snap': snap, 'v': vals})
        if section_key == PayrollRow.SECTION_SUMMARY:
            for k in (
                'base_salary',
                'leave_pay',
                'sick_pay',
                'trip_pay',
                'bonus',
                'aid',
                'advance',
                'total_income',
                'jshds',
                'inps',
                'other_deduct',
                'to_pay',
                'paid',
            ):
                totals[k] = money(totals.get(k, 0)) + money((r.values or {}).get(k))

    ctx.update(
        {
            'lined': lined,
            'totals': totals,
            'total_count': len(lined),
            'aid_types': AID_TYPES,
            'aid_bases': AID_BASES,
            'aid_methods': AID_METHODS,
            'advance_types': ADVANCE_TYPES,
            'bonus_calc_bases': BONUS_CALC_BASES,
        }
    )
    template = {
        'summary': 'hr/payroll/summary.html',
        'tabel': 'hr/payroll/tabel.html',
        'leave': 'hr/payroll/leave.html',
        'sick': 'hr/payroll/sick.html',
        'trip': 'hr/payroll/trip.html',
        'bonus': 'hr/payroll/bonus.html',
        'aid': 'hr/payroll/aid.html',
        'tax': 'hr/payroll/tax.html',
        'deduct': 'hr/payroll/deduct.html',
        'jshds': 'hr/payroll/jshds.html',
    }.get(section, 'hr/payroll/summary.html')
    return render(request, template, ctx)


@require_safe
def payroll_archive_download(request, pk):
    ensure_hr_seed()
    item = get_object_or_404(PayrollArchiveFile, pk=pk)
    if item.file:
        return redirect(item.file.url)
    # Stub CSV content when no real file uploaded yet
    body = f'year,month,title\n{item.year},{item.month or ""},{item.title}\n'
    resp = HttpResponse(body, content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="{item.title}"'
    return resp


@require_safe
def payroll_attachment(request, pk, mode='download'):
    """Download or inline-view a sick-sheet PDF attached to a payroll row."""
    ensure_hr_seed()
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


