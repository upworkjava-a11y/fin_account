"""Payroll (Maosh) tests: calendar, calculation chain, approval, Excel, access, dashboard (HR6 WP10)."""

from datetime import date
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from core.testing import eri_client, guest_client

from . import payroll_calc as calc
from .models import (
    Department,
    Employee,
    EmployeeMonthSnapshot,
    PayrollAudit,
    PayrollMonthCalendar,
    PayrollPeriod,
    PayrollRow,
    PayrollSettings,
    ProductionCalendarDay,
    Workplace,
)
from .payroll import calendar_stats
from .payroll_excel import build_section_workbook

D = Decimal
YEAR = 2026


def make_employee(salary='8500000', pinfl='30000000000001', hired=date(2025, 1, 1), staj=60, last='Testov'):
    dept, _ = Department.objects.get_or_create(name_uz='Sinov bo‘limi', defaults={'name_ru': 'Тест'})
    wp = Workplace.objects.create(
        department=dept, classifier_title='Xodim', title_uz='Xodim', stavka=D('1.00'),
        salary_mode=Workplace.SALARY_AMOUNT, salary_amount=D(salary), status=Workplace.STATUS_OCCUPIED,
    )
    return Employee.objects.create(
        workplace=wp, pinfl=pinfl, last_name=last, first_name='Sinov', middle_name='Test',
        hired_at=hired, insurance_tenure_months=staj,
    )


def set_rows(emp, year, month, **sections):
    for section, values in sections.items():
        PayrollRow.objects.update_or_create(
            year=year, month=month, section=section, employee=emp, defaults={'values': values}
        )


def result(emp, year=2026, month=12):
    return calc.compute_month(year, month)[emp.id]


class ProductionCalendarTests(TestCase):
    """Official 2026 calendar (Decree PF-257). The mock's 26 for 6-day December is a known source error."""

    def test_seeded_2026_numbers(self):
        self.assertTrue(ProductionCalendarDay.objects.filter(date__year=2026).exists())
        for (y, m), (w5, w6) in {
            (2026, 1): (20, 24),
            (2026, 11): (21, 25),
            (2026, 12): (22, 25),
        }.items():
            s = calendar_stats(y, m)
            self.assertEqual((s['work_5'], s['work_6']), (w5, w6), (y, m))

    def test_saved_row_without_days_equals_no_row(self):
        before = calendar_stats(2026, 12)
        cal = PayrollMonthCalendar.objects.create(year=2026, month=12)
        after = calendar_stats(2026, 12, cal)
        self.assertEqual((before['work_5'], before['work_6']), (after['work_5'], after['work_6']))

    def test_year_without_data_uses_weekends_only(self):
        s = calendar_stats(2027, 1)
        self.assertFalse(s['has_official'])
        self.assertEqual((s['work_5'], s['work_6']), (21, 26))
        cal = PayrollMonthCalendar.objects.create(year=2027, month=1, extra_days_5=[5], extra_days_6=[5])
        s2 = calendar_stats(2027, 1, cal)
        self.assertEqual((s2['work_5'], s2['work_6']), (20, 25))

    def test_manual_day_on_a_rest_day_is_not_counted_twice(self):
        cal = PayrollMonthCalendar.objects.create(year=2026, month=11, extra_days_5=[1], extra_days_6=[1])  # Sunday
        s = calendar_stats(2026, 11, cal)
        self.assertEqual(s['work_5'], 21)
        self.assertEqual(s['extra_5'], 0)


class CalcTests(TestCase):
    def setUp(self):
        self.emp = make_employee()

    def test_plain_month_without_input(self):
        r = result(self.emp)
        s = r['summary']
        self.assertEqual(s['tabel'], D('8500000.00'))
        self.assertEqual(s['jami'], D('8500000.00'))
        self.assertEqual(s['jshds'], D('1020000.00'))
        self.assertEqual(s['inps'], D('8500.00'))  # informational, inside JShDS
        self.assertEqual(s['net'], D('7480000.00'))
        self.assertEqual(s['opening_company'], D('0'))

    def test_averages_without_history_use_salary_and_25_3(self):
        info = result(self.emp)['info']
        self.assertEqual(info['avg_monthly'], D('8500000.00'))
        self.assertEqual(info['avg_daily'], (D('8500000') / D('25.3')).quantize(D('0.01')))
        snap = EmployeeMonthSnapshot.objects.get(employee=self.emp, year=2026, month=12)
        self.assertEqual(snap.avg_daily, info['avg_daily'])

    def test_unpaid_days_reduce_oklad(self):
        set_rows(self.emp, 2026, 12, tabel={'unpaid_days': '2'})
        r = result(self.emp)
        self.assertEqual(r['tabel']['actual'], D('20'))
        self.assertEqual(r['tabel']['oklad'], (D('8500000') / 22 * 20).quantize(D('0.01')))

    def test_leave_uses_average_daily(self):
        set_rows(self.emp, 2026, 12, leave={'main_days': '10'})
        r = result(self.emp)
        self.assertEqual(r['leave']['total_sum'], (10 * r['info']['avg_daily']).quantize(D('0.01')))
        self.assertEqual(r['tabel']['actual'], D('12'))  # 22 work days - 10 leave days

    def test_sick_sheet_splits_employer_and_state(self):
        set_rows(self.emp, 2026, 12, sick={'lines': [{'number': '1', 'start': '2026-12-01', 'end': '2026-12-05'}]})
        r = result(self.emp)
        line = r['sick']['lines'][0]
        self.assertEqual(line['cal_days'], 5)
        # 60 months before hire + 23 months here = 83 months of insurance tenure -> 80% tier
        self.assertEqual(line['pct'], D('80'))
        avg = r['info']['avg_daily']
        self.assertEqual(line['employer'], (3 * avg * D('0.8')).quantize(D('0.01')))
        self.assertEqual(line['state'], (2 * avg * D('0.8')).quantize(D('0.01')))

    def test_trip_advance_settlement(self):
        set_rows(self.emp, 2026, 12, trip={'lines': [
            {'start': '2026-12-02', 'end': '2026-12-04', 'per_diem': '300000', 'advance': '200000'},
            {'start': '2026-12-10', 'end': '2026-12-10', 'per_diem': '50000', 'advance': '80000'},
        ]})
        r = result(self.emp)
        self.assertEqual(r['trip']['to_emp'], D('100000'))
        self.assertEqual(r['trip']['back'], D('30000'))
        self.assertEqual(r['trip']['days'], 4)

    def test_bonus_percent_of_oklad(self):
        set_rows(self.emp, 2026, 12, bonus={'u_kpi': '10', 'm_year': '5'})
        r = result(self.emp)
        self.assertEqual(r['bonus']['ustama'], D('850000.00'))
        self.assertEqual(r['bonus']['mukofot'], D('425000.00'))

    def test_aid_exempt_needs_a_known_limit(self):
        set_rows(self.emp, 2026, 12, aid={'aid_lines': [
            {'type': '3-Farzand tug‘ilishi munosabati bilan', 'base': '3-Aniq summa', 'amount': '2000000'}]})
        r = result(self.emp)
        self.assertTrue(r['aid']['exempt_unknown'])
        self.assertEqual(r['aid']['exempt'], D('0'))
        cfg = PayrollSettings.load()
        cfg.aid_limits = {'3': 1500000}
        cfg.save()
        r = result(self.emp)
        self.assertEqual(r['aid']['exempt'], D('1500000.00'))
        self.assertEqual(r['aid']['taxable'], D('500000.00'))

    def test_deduction_cap_warning_and_error(self):
        set_rows(self.emp, 2026, 12, deduct={'mandatory': [{'type': 'Aliment', 'pct': '60'}]})
        r = result(self.emp)
        self.assertEqual([f['level'] for f in r['section_flags']['deduct']], ['warn'])
        set_rows(self.emp, 2026, 12, deduct={'mandatory': [{'type': 'Aliment', 'pct': '120'}]})
        r = result(self.emp)
        self.assertTrue(r['errors'])
        self.assertTrue(any(f['level'] == 'error' for f in r['section_flags']['deduct']))

    def test_tax_rate_override_and_privilege(self):
        set_rows(self.emp, 2026, 12, tax={'jshds_rate': '10', 'jshds_priv': [{'number': '1', 'rate': '4'}]})
        r = result(self.emp)
        self.assertEqual(r['tax']['jshds_eff'], D('6'))
        self.assertEqual(r['summary']['jshds'], D('510000.00'))

    def test_debts_chain_and_chain_start(self):
        # No saved data at all: nothing accumulates from the 2025 hire date.
        self.assertEqual(result(self.emp, 2026, 12)['summary']['opening_company'], D('0'))
        # Data in November: December opens with November's unpaid net salary.
        set_rows(self.emp, 2026, 11, summary={'paid': '1000000'})
        nov = result(self.emp, 2026, 11)['summary']
        dec = result(self.emp, 2026, 12)['summary']
        self.assertEqual(nov['close_company'], nov['net'] - D('1000000'))
        self.assertEqual(dec['opening_company'], nov['close_company'])
        self.assertEqual(calc.first_data_month((2026, 12)), (2026, 11))

    def test_overpayment_becomes_employee_debt(self):
        set_rows(self.emp, 2026, 12, summary={'paid': '9000000'})
        s = result(self.emp)['summary']
        self.assertEqual(s['close_company'], D('0'))
        self.assertEqual(s['close_employee'], D('9000000') - s['net'])


class WorkflowTests(TestCase):
    def setUp(self):
        self.emp = make_employee()
        self.client = eri_client()
        self.url = reverse('hr_payroll')

    def post(self, data, year=2026, month=1, section='tabel'):
        data = {'year': str(year), 'month': str(month), 'section': section, **data}
        return self.client.post(self.url, data)

    def test_blank_form_save_creates_no_data(self):
        self.post({'action': 'save_rows', f'e{self.emp.id}__unpaid_days': ''})
        self.assertFalse(PayrollRow.objects.exists())

    def test_save_rows_stores_manual_values(self):
        self.post({'action': 'save_rows', f'e{self.emp.id}__unpaid_days': '3'})
        row = PayrollRow.objects.get(section='tabel', employee=self.emp, month=1)
        self.assertEqual(row.values['unpaid_days'], '3')

    def test_sections_render_for_registered_user(self):
        for section in ('summary', 'employee', 'calendar', 'tabel', 'leave', 'sick', 'trip', 'bonus',
                        'aid', 'tax', 'deduct', 'jshds'):
            page = self.client.get(self.url, {'year': 2026, 'month': 12, 'section': section})
            self.assertEqual(page.status_code, 200, section)

    def test_approve_locks_month_and_freezes_averages(self):
        self.post({'action': 'approve'}, section='summary')
        period = PayrollPeriod.objects.get(year=2026, month=1)
        self.assertTrue(period.approved)
        snap = EmployeeMonthSnapshot.objects.get(employee=self.emp, year=2026, month=1)
        self.assertGreater(snap.avg_monthly, 0)
        self.assertEqual(PayrollAudit.objects.filter(action='approve').count(), 1)
        self.post({'action': 'save_rows', f'e{self.emp.id}__unpaid_days': '5'})
        self.assertFalse(PayrollRow.objects.filter(section='tabel', month=1).exists())
        page = self.client.get(self.url, {'year': 2026, 'month': 1, 'section': 'tabel'})
        self.assertNotContains(page, f'name="e{self.emp.id}__unpaid_days"')

    def test_unapprove_needs_reason(self):
        self.post({'action': 'approve'}, section='summary')
        self.post({'action': 'unapprove', 'reason': ''}, section='summary')
        self.assertTrue(PayrollPeriod.objects.get(year=2026, month=1).approved)
        self.post({'action': 'unapprove', 'reason': 'Xato kiritilgan'}, section='summary')
        self.assertFalse(PayrollPeriod.objects.get(year=2026, month=1).approved)
        self.assertEqual(PayrollAudit.objects.get(action='unapprove').reason, 'Xato kiritilgan')

    def test_cannot_approve_future_month(self):
        self.post({'action': 'approve'}, year=date.today().year, month=12, section='summary')
        today = date.today()
        if (today.year, today.month) < (today.year, 12):
            self.assertFalse(PayrollPeriod.objects.filter(approved=True).exists())

    def test_cannot_approve_with_errors(self):
        set_rows(self.emp, 2026, 1, deduct={'mandatory': [{'type': 'Aliment', 'pct': '150'}]})
        self.post({'action': 'approve'}, section='summary')
        self.assertFalse(PayrollPeriod.objects.filter(approved=True).exists())

    def test_confirm_dialog_shows_totals(self):
        page = self.client.get(self.url, {'year': 2026, 'month': 1, 'section': 'summary', 'confirm': '1'})
        self.assertContains(page, 'Oyni tasdiqlash')
        self.assertContains(page, 'data-autoopen')

    def test_registered_user_does_not_get_demo_data(self):
        Employee.objects.all().delete()
        Workplace.objects.all().delete()
        self.client.get(self.url, {'year': 2026, 'month': 12})
        self.assertFalse(Employee.objects.exists())


class GuestAccessTests(TestCase):
    def test_guest_gets_demo_and_cannot_write(self):
        client = guest_client()
        page = client.get(reverse('hr_payroll'), {'year': 2026, 'month': 12})
        self.assertEqual(page.status_code, 200)
        emp = Employee.objects.first()
        self.assertIsNotNone(emp)
        client.post(reverse('hr_payroll'), {
            'action': 'save_rows', 'year': '2026', 'month': '12', 'section': 'tabel',
            f'e{emp.id}__unpaid_days': '4',
        })
        self.assertFalse(PayrollRow.objects.exists())


class ExcelTests(TestCase):
    def setUp(self):
        self.emp = make_employee()
        self.client = eri_client()
        self.url = reverse('hr_payroll')

    def _upload(self, content, section='tabel', month=12, **extra):
        f = SimpleUploadedFile('x.xlsx', content, content_type='application/octet-stream')
        return self.client.post(self.url, {
            'action': 'import', 'year': '2026', 'month': str(month), 'section': section,
            'excel_file': f, **extra,
        })

    def test_section_roundtrip(self):
        set_rows(self.emp, 2026, 12, tabel={'unpaid_days': '2'})
        content = build_section_workbook('tabel', 2026, 12, with_data=True)
        wb = load_workbook(BytesIO(content))
        self.assertIn('meta', wb.sheetnames)
        PayrollRow.objects.all().delete()
        self._upload(content)
        self.assertEqual(PayrollRow.objects.get(section='tabel').values['unpaid_days'], '2')

    def test_import_rejects_other_month_and_missing_meta(self):
        content = build_section_workbook('tabel', 2026, 12, with_data=True)
        self._upload(content, month=11)
        self.assertFalse(PayrollRow.objects.exists())
        wb = load_workbook(BytesIO(content))
        del wb['meta']
        buf = BytesIO()
        wb.save(buf)
        self._upload(buf.getvalue())
        self.assertFalse(PayrollRow.objects.exists())

    def test_import_is_blocked_in_locked_month(self):
        content = build_section_workbook('tabel', 2026, 1, with_data=True)
        PayrollPeriod.objects.create(year=2026, month=1, approved=True)
        self._upload(content, month=1)
        self.assertFalse(PayrollRow.objects.exists())


class DashboardAndArchiveTests(TestCase):
    def setUp(self):
        self.emp = make_employee()
        self.client = eri_client()

    def test_dashboard_scopes_render_with_and_without_data(self):
        url = reverse('hr_dashboard')
        for qs in ({}, {'scope': 'division'}, {'scope': 'dept'}, {'scope': 'employee'}, {'approved': '1'}):
            self.assertEqual(self.client.get(url, qs).status_code, 200, qs)
        set_rows(self.emp, 2026, 12, summary={'paid': '1000'})
        page = self.client.get(url, {'year': 2026})
        self.assertEqual(page.status_code, 200)

    def test_employee_scope_lists_employees_without_selection(self):
        from .payroll_dashboard import build

        set_rows(self.emp, 2026, 12, summary={'paid': '1000'})
        data = build(2026, scope='employee', today=date(2026, 12, 17))
        self.assertEqual([e['id'] for e in data['employees']], [self.emp.id])
        picked = build(2026, scope='employee', emp_id=self.emp.id, today=date(2026, 12, 17))
        self.assertEqual(len(picked['panel']['rows']), 12)
        self.assertTrue(picked['has_data'])

    def test_empty_charts_show_no_data_message(self):
        from .payroll_dashboard import line_chart

        self.assertIn('dash-empty', str(line_chart({2026: {}}, [2026])))

    def test_dashboard_totals_match_summary(self):
        from .payroll_dashboard import build

        set_rows(self.emp, 2026, 12, summary={'paid': '0'})
        data = build(2026, today=date(2026, 12, 17))
        self.assertEqual(data['totals']['jami'], result(self.emp)['summary']['jami'])

    def test_archive_empty_without_data(self):
        page = self.client.get(self.url_archive())
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Arxivda fayl yo‘q')

    def url_archive(self):
        return reverse('hr_payroll') + '?year=archive'

    def test_archive_month_is_a_real_workbook(self):
        from .payroll_archive import build_month_xlsx

        set_rows(self.emp, 2022, 3, summary={'paid': '500'})
        content = build_month_xlsx(2022, 3)
        self.assertTrue(content.startswith(b'PK'))
        self.assertIn('meta', load_workbook(BytesIO(content)).sheetnames)


class MigrationSafetyTests(TestCase):
    def test_demo_cleanup_keeps_user_rows(self):
        from importlib import import_module

        mig = import_module('hr.migrations.0006_hr5_payroll_approval_tabel')
        emp = make_employee()
        keep = PayrollRow.objects.create(year=2026, month=1, section='tabel', employee=emp, values={'unpaid_days': '2'})
        legacy = PayrollRow.objects.create(
            year=2026, month=1, section='leave', employee=emp, values={'work_type': '1-Vaqtbay', 'week_days': '5 kun'}
        )
        from django.apps import apps as global_apps

        mig.assign_tabel_and_drop_demo(global_apps, None)
        self.assertTrue(PayrollRow.objects.filter(pk=keep.pk).exists())
        self.assertFalse(PayrollRow.objects.filter(pk=legacy.pk).exists())
