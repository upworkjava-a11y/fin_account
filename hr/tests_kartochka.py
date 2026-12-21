"""HR7 kadrlar kartochkasi acceptance checks."""

from datetime import date
from decimal import Decimal
from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from core.testing import eri_client, guest_client

from .models import Department, Employee, EmployeeDocument, HireDraft, HrOrder, LaborContract, Workplace, ensure_hr_seed
from .org import next_prefixed_number
from .tests import UZ_PERSON, today


def _vacant(**extra):
    data = {
        'classifier_title': 'Sinov',
        'title_uz': 'Sinov lavozim',
        'stavka': Decimal('1.00'),
        'salary_amount': Decimal('1000000'),
        'status': Workplace.STATUS_VACANT,
    }
    data.update(extra)
    return data


class KartochkaHr7Tests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.root = Department.objects.get(is_none=True)

    def test_a4_one_occupied_plus_one_vacant_is_two(self):
        dept = Department.objects.create(parent=self.root, name_uz='Hisob A4', name_ru='Учёт')
        filled = Workplace.objects.create(department=dept, **_vacant(title_uz='Buxgalter', status=Workplace.STATUS_OCCUPIED))
        Employee.objects.create(
            workplace=filled, pinfl='31111111111112', last_name='Aliyev', first_name='Ali',
            status=Employee.STATUS_ACTIVE, hired_at=date(2024, 1, 1),
        )
        vacant = Workplace.objects.create(department=dept, **_vacant(title_uz='Kassir'))
        page = self.client.get(f"{reverse('hr_employees')}?dept={dept.id}")
        self.assertContains(page, '— 2 ish o‘rni (1')
        self.client.post(reverse('hr_workplace_delete', args=[vacant.id]))
        page = self.client.get(f"{reverse('hr_employees')}?dept={dept.id}")
        self.assertContains(page, '— 1 ish o‘rni (1')
        vacant.closed_at = None
        # closed seats are not counted
        gone = Workplace.objects.create(department=dept, **_vacant(title_uz='Yopiq'))
        gone.closed_at = gone.created_at
        gone.save(update_fields=['closed_at'])
        self.assertEqual(dept.seat_count, 1)

    def test_a2_empty_department_closes_and_stays_closed(self):
        tech = Department.objects.get(name_uz='Texnik bo‘lim')
        # free the demo department: close its vacant seats first only if no employees
        self.assertEqual(tech.employee_count, 0)
        response = self.client.post(reverse('hr_department_close', args=[tech.id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Department.objects.filter(pk=tech.pk, closed_at__isnull=True).exists())
        again = self.client.get(reverse('hr_employees'))
        self.assertNotContains(again, 'Texnik bo‘lim')
        guest = guest_client()
        guest_page = guest.get(reverse('hr_employees'))
        self.assertNotContains(guest_page, 'Texnik bo‘lim')

    def test_a2_child_with_employee_blocks_and_names_child(self):
        parent = Department.objects.create(parent=self.root, name_uz='A bo‘linma')
        child = Department.objects.create(parent=parent, name_uz='Hamshiralar sinov')
        seat = Workplace.objects.create(department=child, **_vacant(status=Workplace.STATUS_OCCUPIED))
        Employee.objects.create(
            workplace=seat, pinfl='31111111111113', last_name='Valiyeva', first_name='Vali',
            status=Employee.STATUS_ACTIVE, hired_at=date(2024, 1, 1),
        )
        response = self.client.post(reverse('hr_department_close', args=[parent.id]), follow=True)
        self.assertContains(response, 'Hamshiralar sinov')
        self.assertTrue(Department.objects.filter(pk=parent.pk, closed_at__isnull=True).exists())

    def test_a2_archive_survives_department_close(self):
        dept = Department.objects.create(parent=self.root, name_uz='Arxiv bo‘lim')
        seat = Workplace.objects.create(department=dept, **_vacant(title_uz='Arxivchi', status=Workplace.STATUS_OCCUPIED))
        emp = Employee.objects.create(
            workplace=seat, pinfl='31111111111114', last_name='Arxivov', first_name='Arxiv',
            status=Employee.STATUS_ACTIVE, hired_at=date(2024, 1, 1), passport_series='AE', passport_number='1010101',
        )
        emp.status = Employee.STATUS_DISMISSED
        emp.dismissed_at = date(2025, 1, 1)
        emp.save()
        seat.status = Workplace.STATUS_VACANT
        seat.save(update_fields=['status'])
        self.client.post(reverse('hr_department_close', args=[dept.id]))
        card = self.client.get(reverse('hr_employee_card', args=[emp.id]))
        self.assertEqual(card.status_code, 200)
        self.assertContains(card, 'Arxivov')
        self.assertContains(card, 'Arxivchi')
        self.assertContains(card, 'Arxiv bo‘lim')

    def test_a2_guest_cannot_delete(self):
        dept = Department.objects.create(parent=self.root, name_uz='Mehmon bo‘lim')
        guest = guest_client()
        response = guest.post(reverse('hr_department_close', args=[dept.id]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Department.objects.filter(pk=dept.pk, closed_at__isnull=True).exists())

    def test_a3_vacant_seat_delete_drops_count(self):
        dept = Department.objects.create(parent=self.root, name_uz='Vacant bo‘lim')
        seat = Workplace.objects.create(department=dept, **_vacant())
        page = self.client.get(f"{reverse('hr_employees')}?dept={dept.id}")
        self.assertContains(page, reverse('hr_workplace_delete', args=[seat.id]))
        self.client.post(reverse('hr_workplace_delete', args=[seat.id]))
        self.assertFalse(Workplace.objects.filter(pk=seat.pk).exists())
        page = self.client.get(f"{reverse('hr_employees')}?dept={dept.id}")
        self.assertNotContains(page, reverse('hr_workplace_delete', args=[seat.id]))

    def test_a5_tree_cycle_and_duplicate_name(self):
        self.client.post(reverse('hr_department_new'), {'parent_id': 'none', 'name_uz': 'A nomli', 'name_ru': ''})
        a = Department.objects.get(name_uz='A nomli')
        self.client.post(reverse('hr_department_new'), {'parent_id': str(a.id), 'name_uz': 'B nomli', 'name_ru': ''})
        b = Department.objects.get(name_uz='B nomli')
        page = self.client.get(f"{reverse('hr_employees')}?dept={b.id}")
        html = page.content.decode()
        self.assertLess(html.find('A nomli'), html.find('B nomli'))
        import re
        a_row = re.search(rf'<tr[^>]*data-id="{a.id}"[^>]*>.*?</tr>', html, re.S).group(0)
        b_row = re.search(rf'<tr[^>]*data-id="{b.id}"[^>]*>.*?</tr>', html, re.S).group(0)
        self.assertIn('Bo‘linma', a_row)
        self.assertIn('Bo‘lim', b_row)
        self.assertIn(f'data-parent="{a.id}"', b_row)
        self.assertIn('padding-left: calc(1rem + 1 * 1.35rem)', b_row)
        self.assertIn('hr-guide-end', b_row)
        for parent, title in ((self.root.id, 'Root seat'), (a.id, 'A seat'), (b.id, 'B seat')):
            created = self.client.post(reverse('hr_workplace_new'), {
                'department_id': str(parent),
                'classifier_title': title,
                'title_uz': title,
                'stavka_whole': '1',
                'stavka_frac': '00',
                'salary_amount': '1000000',
                'count': '1',
            })
            self.assertEqual(created.status_code, 302, title)
        form = self.client.get(reverse('hr_workplace_new') + f'?dept={b.id}')
        labels = [line for line in form.content.decode().splitlines() if '<option' in line]
        joined = '\n'.join(labels)
        self.assertLess(joined.find('A nomli'), joined.find('B nomli'))
        cycle = self.client.post(reverse('hr_department_edit', args=[a.id]), {
            'parent_id': str(b.id), 'name_uz': 'A nomli', 'name_ru': '',
        })
        self.assertEqual(cycle.status_code, 200)
        a.refresh_from_db()
        self.assertNotEqual(a.parent_id, b.id)
        dup = self.client.post(reverse('hr_department_new'), {'parent_id': 'none', 'name_uz': 'A nomli', 'name_ru': ''})
        self.assertEqual(dup.status_code, 200)
        self.assertEqual(Department.objects.filter(name_uz='A nomli', closed_at__isnull=True).count(), 1)

    def test_a6_seat_title_follows_workplace_not_stale_draft(self):
        seat = Workplace.objects.filter(title_uz='Bosh vrach', status=Workplace.STATUS_VACANT).first()
        if seat is None:
            seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
            seat.title_uz = 'Bosh vrach'
            seat.save(update_fields=['title_uz'])
        other = Workplace.objects.filter(status=Workplace.STATUS_VACANT).exclude(pk=seat.pk).first()
        other.title_uz = 'Bosh mikrobiolog'
        other.stavka = Decimal('1.00')
        other.save(update_fields=['title_uz', 'stavka'])
        person = dict(UZ_PERSON, hire_mode='electronic', pinfl='36666666666661', passport_number='7111111')
        self.client.post(reverse('hr_hire', args=[seat.id]), person)
        self.client.post(reverse('hr_hire_eform', args=[seat.id]), {'form_type': 1})
        seat.title_uz = 'Bosh vrach yangi'
        seat.stavka = Decimal('0.75')
        seat.save(update_fields=['title_uz', 'stavka'])
        from .tests import step_post
        self.client.post(reverse('hr_econtract_step', args=[seat.id, 1]), step_post('parties', 1))
        step = self.client.get(reverse('hr_econtract_step', args=[seat.id, 2]))
        self.assertEqual(step.status_code, 200)
        self.assertContains(step, 'Bosh vrach yangi')
        self.assertNotContains(step, 'Bosh mikrobiolog')
        self.assertContains(step, '0.75')
        self.client.post(
            reverse('hr_hire', args=[other.id]),
            dict(UZ_PERSON, hire_mode='electronic', pinfl='36666666666662', passport_number='7111112'),
        )
        self.client.post(reverse('hr_hire_eform', args=[other.id]), {'form_type': 1})
        self.client.post(reverse('hr_econtract_step', args=[other.id, 1]), step_post('parties', 1))
        other_step = self.client.get(reverse('hr_econtract_step', args=[other.id, 2]))
        self.assertEqual(other_step.status_code, 200)
        self.assertContains(other_step, 'Bosh mikrobiolog')
        self.assertNotContains(other_step, 'Bosh vrach yangi')

    def test_a7_order_number_suggests_contract_number(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        suggested = next_prefixed_number('E-')
        self.client.post(reverse('hr_hire', args=[seat.id]), dict(UZ_PERSON, hire_mode='paper', pinfl='36666666666663', passport_number='7111113'))
        self.client.post(reverse('hr_hire_contract', args=[seat.id]), {'action': 'accept_privacy'})
        page = self.client.get(reverse('hr_hire_contract', args=[seat.id]))
        self.assertContains(page, f'value="{suggested}"')
        self.assertContains(page, 'PDF yuklab olish')

    def test_a9_paper_hire_lands_on_card_and_pdf_downloads(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        self.client.post(reverse('hr_hire', args=[seat.id]), dict(UZ_PERSON, hire_mode='paper', pinfl='36666666666664', passport_number='7111114'))
        self.client.post(reverse('hr_hire_contract', args=[seat.id]), {'action': 'accept_privacy'})
        save = self.client.post(reverse('hr_hire_contract', args=[seat.id]), {
            'contract_number': 'E-QA',
            'contract_date': today(),
            'indefinite': 'on',
            'contract_type': 'main',
            'start_date': today(),
            'stavka': '1.00',
            'order_number': 'E-QA',
            'order_date': today(),
        })
        emp = Employee.objects.get(pinfl='36666666666664')
        self.assertEqual(save.url, reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')
        card = self.client.get(save.url)
        self.assertContains(card, 'Mehnat shartnomasi')
        self.assertContains(card, 'Ishga qabul qilish buyrug‘i')
        self.assertContains(card, 'Imzolangan nusxani yuklash')
        order = emp.documents.get(kind='order_hire')
        pdf = self.client.get(reverse('hr_document_download', args=[order.id]))
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        from django.core.files.uploadedfile import SimpleUploadedFile
        uploaded = self.client.post(
            reverse('hr_document_signed', args=[order.id]),
            {'file': SimpleUploadedFile('scan.pdf', b'%PDF-1.4 signed', content_type='application/pdf')},
        )
        self.assertEqual(uploaded.status_code, 302)
        order.refresh_from_db()
        self.assertTrue(order.file)
        generated = self.client.get(reverse('hr_document_download', args=[order.id]))
        self.assertTrue(generated.content.startswith(b'%PDF'))

    def test_a10_active_pinfl_and_passport_are_blocked(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        active = Employee.objects.filter(status=Employee.STATUS_ACTIVE).first()
        blocked = self.client.post(reverse('hr_hire', args=[seat.id]), dict(
            UZ_PERSON, hire_mode='paper', pinfl=active.pinfl, passport_series='ZZ', passport_number='0000001',
        ))
        self.assertEqual(blocked.status_code, 200)
        self.assertContains(blocked, 'allaqachon korxona xodimi')
        self.assertContains(blocked, active.last_name)
        passport = self.client.post(reverse('hr_hire', args=[seat.id]), dict(
            UZ_PERSON,
            hire_mode='paper',
            pinfl='36666666666665',
            passport_series=active.passport_series,
            passport_number=active.passport_number,
        ))
        self.assertEqual(passport.status_code, 200)
        self.assertContains(passport, 'allaqachon korxona xodimi')

    def test_a10_dismissed_person_can_be_restored(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        emp = Employee.objects.create(
            workplace=seat, pinfl='36666666666666', last_name='Qaytgan', first_name='Ali',
            passport_series='AF', passport_number='1212121', status=Employee.STATUS_DISMISSED,
            dismissed_at=date(2025, 5, 1), hired_at=date(2024, 1, 1),
        )
        seat.status = Workplace.STATUS_VACANT
        seat.save(update_fields=['status'])
        docs_before = emp.documents.count()
        target = Workplace.objects.filter(status=Workplace.STATUS_VACANT).exclude(pk=seat.pk).first()
        response = self.client.post(reverse('hr_hire', args=[target.id]), dict(
            UZ_PERSON, hire_mode='paper', pinfl=emp.pinfl, passport_series='AF', passport_number='1212121',
            last_name='Qaytgan', first_name='Ali',
        ))
        self.assertEqual(response.status_code, 302)
        self.client.post(reverse('hr_hire_contract', args=[target.id]), {'action': 'accept_privacy'})
        self.client.post(reverse('hr_hire_contract', args=[target.id]), {
            'contract_number': 'R-1', 'contract_date': today(), 'indefinite': 'on',
            'contract_type': 'main', 'start_date': today(), 'stavka': '1.00',
            'order_number': 'R-1', 'order_date': today(),
        })
        emp.refresh_from_db()
        self.assertEqual(emp.status, Employee.STATUS_ACTIVE)
        self.assertEqual(emp.workplace_id, target.id)
        self.assertGreaterEqual(emp.documents.count(), docs_before)

    def test_a11_roster_excludes_vacancies_and_excel_matches(self):
        active = Employee.objects.filter(status=Employee.STATUS_ACTIVE).count()
        page = self.client.get(reverse('hr_employee_roster'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, f'Jami: {active}')
        self.assertNotContains(page, 'Bosh mikrobiolog')
        export = self.client.get(reverse('hr_employee_roster'), {'export': '1'})
        self.assertEqual(export.status_code, 200)
        wb = load_workbook(BytesIO(export.content))
        rows = list(wb.active.iter_rows(values_only=True))
        self.assertEqual(len(rows) - 1, active)

    def test_root_folder_stays_separate(self):
        import re

        doctors = Department.objects.get(name_uz='Doktorlar bo‘limi')
        nurses = Department.objects.get(name_uz='Hamshiralar')
        kasa = Department.objects.get(name_uz='Kasanachilik')
        page = self.client.get(reverse('hr_employees'))
        html = page.content.decode()

        def row_html(dept_id):
            match = re.search(rf'<tr[^>]*data-id="{dept_id}"[^>]*>.*?</tr>', html, re.S)
            self.assertIsNotNone(match, dept_id)
            return match.group(0)

        root_row = row_html(self.root.id)
        kasa_row = row_html(kasa.id)
        doctor_row = row_html(doctors.id)
        nurse_row = row_html(nurses.id)
        self.assertIn('data-parent="0"', root_row)
        self.assertIn('data-parent="0"', kasa_row)
        self.assertIn('data-parent="0"', doctor_row)
        self.assertIn(f'data-parent="{doctors.id}"', nurse_row)
        self.assertIn('padding-left: calc(1rem + 0 * 1.35rem)', root_row)
        self.assertIn('padding-left: calc(1rem + 0 * 1.35rem)', kasa_row)
        self.assertIn('padding-left: calc(1rem + 0 * 1.35rem)', doctor_row)
        self.assertIn('padding-left: calc(1rem + 1 * 1.35rem)', nurse_row)
        self.assertNotIn('hr-guide', doctor_row)
        self.assertIn('hr-guide-branch', nurse_row)
        dentists = Department.objects.get(name_uz='Tish doktorlar')
        self.assertIn('hr-guide-end', row_html(dentists.id))
        self.assertNotIn('hr-tree-toggle', root_row)
        self.assertIn('hr-tree-toggle', doctor_row)
        self.assertIn('hr-folder is-main', root_row)
        self.assertIn('hr-folder-main', kasa_row)
        self.assertIn('hr-folder-main', doctor_row)
        self.assertNotIn('is-main', nurse_row)
        self.assertNotIn('hr-folder-main', nurse_row)
        self.assertIn('Bo‘linma', doctor_row)
        self.assertIn('Bo‘lim', nurse_row)

    def test_a1_actions_and_language_name(self):
        doctors = Department.objects.get(name_uz='Doktorlar bo‘limi')
        page = self.client.get(f"{reverse('hr_employees')}?dept={doctors.id}")
        self.assertContains(page, 'hr-sticky-actions')
        self.assertContains(page, 'Barcha xodimlar')
        self.assertContains(page, 'Rasmiylashtirish')
        default = self.client.get(reverse('hr_employees'))
        self.assertNotContains(default, 'Bu bo‘limda ish o‘rinlari yo‘q')
        self.client.cookies['django_language'] = 'ru'
        ru = self.client.get(f"{reverse('hr_employees')}?dept={doctors.id}")
        self.assertContains(ru, 'Отдел врачей')
