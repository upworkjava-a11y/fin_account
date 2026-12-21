from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from hr import payroll_calc as calc
from hr.models import Department, Employee, EmployeeMonthSnapshot, PayrollRow, Workplace, ensure_hr_seed


class Command(BaseCommand):
    help = (
        'Create the HR demo company (departments, workplaces, 4 employees). '
        'Guest sessions get it automatically; registered users and admins only see it if you run this. '
        'Use --payroll to also fill 2024-2026 with monthly payroll history so the dashboard charts have data, '
        'and 2020 through the year before the live window so the archive has monthly files.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--payroll', action='store_true', help='Seed 2024-2026 monthly salary snapshots and some business trips.')
        parser.add_argument('--from-year', type=int, default=2024)
        parser.add_argument('--to-year', type=int, default=2026)

    def handle(self, *args, **options):
        ensure_hr_seed()
        if options['payroll']:
            n = self._seed_payroll(options['from_year'], options['to_year'])
            archived = self._seed_archive()
            self.stdout.write(f'Payroll history: {n} monthly snapshots (salary grows ~5% per year).')
            self.stdout.write(f'Archive history: {archived} monthly snapshots, paid in full.')
        self.stdout.write(
            self.style.SUCCESS(
                f'HR demo ready: {Department.objects.count()} departments, '
                f'{Workplace.objects.count()} workplaces, {Employee.objects.count()} employees.'
            )
        )

    def _seed_payroll(self, y0: int, y1: int, base_year: int | None = None) -> int:
        count = 0
        emps = {e.id: e for e in Employee.objects.select_related('workplace')}
        first_emp = min(emps) if emps else None
        anchor = y0 if base_year is None else base_year
        for y in range(y0, y1 + 1):
            for m in range(1, 13):
                calc.ensure_snapshots(y, m)
                factor = Decimal('1') + Decimal('0.05') * (y - anchor) + Decimal('0.004') * (m - 1)
                if factor <= 0:
                    factor = Decimal('0.50')
                for snap in EmployeeMonthSnapshot.objects.filter(year=y, month=m):
                    base = calc.money_or_zero(emps[snap.employee_id].workplace.salary_amount) if snap.employee_id in emps else snap.salary_amount
                    salary = calc.q2(base * factor)
                    snap.salary_amount = salary
                    snap.avg_monthly = salary
                    snap.avg_daily = calc.q2(salary / Decimal('25.3')) if salary else Decimal('0')
                    snap.save(update_fields=['salary_amount', 'avg_monthly', 'avg_daily'])
                    count += 1
                # a business trip every second month (starting in January, so the history chain starts there)
                if first_emp and m % 2 == 1:
                    last = 3 + (m % 4)
                    PayrollRow.objects.update_or_create(
                        year=y, month=m, employee_id=first_emp, section=PayrollRow.SECTION_TRIP,
                        defaults={'values': {'lines': [{
                            'start': date(y, m, 10).isoformat(), 'end': date(y, m, 10 + last - 1).isoformat(),
                            'place': 'Samarqand', 'purpose': 'Hamkor bilan uchrashuv',
                            'per_diem': str(120000 * last + 50000 * (y - y0)), 'travel': str(200000 + 30000 * (y - y0)),
                            'hotel': str(150000 * last), 'other': '0', 'advance': '0', 'order': f'B-{y}{m:02d}',
                        }]}},
                    )
        return count

    def _seed_archive(self) -> int:
        """Fill years before the live window so Arxivlangan hisob-kitoblar has files.

        Months are paid in full, so the older history does not carry a debt into 2024.
        """
        from hr.payroll import live_years

        last_archive_year = min(live_years()) - 1
        if last_archive_year < 2020:
            return 0
        count = self._seed_payroll(2020, last_archive_year, base_year=2024)
        for y in range(2020, last_archive_year + 1):
            for m in range(1, 13):
                results = calc.compute_month(y, m)
                for emp_id, result in results.items():
                    summary = result['summary']
                    paid = summary['net'] + summary['opening_company'] - summary['opening_employee']
                    PayrollRow.objects.update_or_create(
                        year=y,
                        month=m,
                        employee_id=emp_id,
                        section=PayrollRow.SECTION_SUMMARY,
                        defaults={'values': {'paid': str(paid)}},
                    )
        return count
