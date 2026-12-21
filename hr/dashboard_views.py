"""HR moduli uchun dashboard (HR5 TZ §5)."""

from __future__ import annotations

from datetime import date

from django.shortcuts import render
from django.views.decorators.http import require_safe

from . import payroll_dashboard as dash
from .access import demo_seed
from .payroll import live_years
from .payroll_excel import excel_response


def _int(raw):
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


@require_safe
def dashboard(request):
    demo_seed(request)
    today = date.today()
    years = live_years(today)
    year = _int(request.GET.get('year')) or today.year
    if year not in years:
        year = today.year
    scope = request.GET.get('scope') or 'company'
    if scope not in dict(dash.SCOPES):
        scope = 'company'
    compare_all = request.GET.get('compare', 'all') != 'one'
    approved_only = request.GET.get('approved') == '1'
    unit_id = _int(request.GET.get('unit'))
    emp_id = _int(request.GET.get('emp'))
    q = (request.GET.get('q') or '').strip()

    units = dash.division_options() if scope == 'division' else dash.department_options() if scope == 'dept' else []
    if scope in ('division', 'dept') and unit_id is None and units:
        unit_id = units[0].id

    data = dash.build(
        year, scope=scope, unit_id=unit_id, emp_id=emp_id, compare_all=compare_all,
        approved_only=approved_only, q=q, today=today,
    )

    if request.GET.get('export') == '1':
        return excel_response(dash.export_workbook(data), f'dashboard_{scope}_{year}.xlsx')

    ctx = {
        'hr_mode': 'dashboard',
        'd': data,
        'years': years,
        'year': year,
        'scope': scope,
        'scopes': dash.SCOPES,
        'compare_all': compare_all,
        'approved_only': approved_only,
        'unit_id': unit_id,
        'emp_id': emp_id,
        'unit_options': units,
        'q': q,
        'compare_label': f'{min(years)}–{max(years)}',
    }
    template = 'hr/_dashboard_body.html' if request.GET.get('partial') == '1' else 'hr/dashboard.html'
    return render(request, template, ctx)
