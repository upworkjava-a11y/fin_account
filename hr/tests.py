from datetime import date
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.testing import eri_client

from . import contract_texts as T
from .contracts import STEP_KEYS, apply_step, build_contract_blocks, default_data
from .models import (
    Department,
    Employee,
    EmployeeDocument,
    HireDraft,
    HrOrder,
    LaborContract,
    Workplace,
    ensure_hr_seed,
)
from .pdfgen import render_pdf
from .services import is_cyrillic_name, parse_stavka


UZ_PERSON = {
    'citizenship': 'uz',
    'passport_series': 'AA',
    'passport_number': '7654321',
    'pinfl': '35555555555551',
    'last_name': 'Karimova',
    'first_name': 'Dilnoza',
    'middle_name': 'Aziz qizi',
    'birth_date': '12.03.1992',
    'gender': 'female',
}


def today():
    return date.today().strftime('%d.%m.%Y')


class HrModuleTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()

    def test_personnel_card_loads(self):
        response = self.client.get(reverse('hr_employees'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bo‘lim yaratish')

    def test_seat_count_includes_vacant(self):
        """1 occupied worker + 1 vacant seat → Ish o‘rinlari soni = 2, not 1 (HR4 A4)."""
        root = Department.objects.filter(is_none=True).first()
        dept = Department.objects.create(parent=root, name_uz='Sinov bo‘limi', name_ru='Тестовый')
        filled = Workplace.objects.create(
            department=dept, classifier_title='Buxgalter', title_uz='Buxgalter',
            status=Workplace.STATUS_OCCUPIED, salary_amount=Decimal('3000000'),
        )
        Employee.objects.create(
            workplace=filled, pinfl='31111111111111', last_name='Aliyev', first_name='Ali',
            middle_name='Vali o‘g‘li', status=Employee.STATUS_ACTIVE, hired_at=date(2024, 1, 1),
        )
        Workplace.objects.create(
            department=dept, classifier_title='Kassir', title_uz='Kassir',
            status=Workplace.STATUS_VACANT, salary_amount=Decimal('2500000'),
        )
        self.assertEqual(dept.employee_count, 1)
        self.assertEqual(dept.seat_count, 2)
        self.assertEqual(dept.vacant_count, 1)

        page = self.client.get(f"{reverse('hr_employees')}?dept={dept.id}")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Ish o‘rinlari soni')
        self.assertContains(page, '— 2 ish o‘rni (1')
        self.assertContains(page, '1 band')
        self.assertContains(page, '1 vakant')
        # badge next to the name uses the tree total (same as own for a leaf)
        self.assertContains(page, f'data-dept-name="{dept.name_uz}"')
        html = page.content.decode()
        idx = html.find(f'data-dept-name="{dept.name_uz}"')
        chunk = html[idx:idx + 700]
        self.assertRegex(chunk, r'hr-dept-count[^>]*>\s*2\s*<')
        self.assertIn('<strong>2</strong>', chunk)

    def test_create_department_rejects_latin_russian_name(self):
        response = self.client.post(
            reverse('hr_department_new'),
            {'parent_id': 'none', 'name_uz': 'Yangi bo‘lim', 'name_ru': 'Technical'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'rus tilida')
        self.assertFalse(Department.objects.filter(name_uz='Yangi bo‘lim').exists())

    def test_create_workplace_with_staff_table(self):
        dept = Department.objects.filter(is_none=False).first()
        before = Workplace.objects.filter(department=dept, status=Workplace.STATUS_VACANT).count()
        response = self.client.post(
            reverse('hr_workplace_new'),
            {
                'department_id': str(dept.id),
                'classifier_title': 'Hamshira',
                'title_uz': 'Hamshira',
                'stavka_whole': '0',
                'stavka_frac': '50',
                'salary_staff': 'on',
                'salary_amount': '',
                'count': '2',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Workplace.objects.filter(department=dept, status=Workplace.STATUS_VACANT).count(),
            before + 2,
        )
        seat = Workplace.objects.filter(title_uz='Hamshira').first()
        self.assertEqual(seat.stavka, Decimal('0.50'))
        self.assertEqual(seat.salary_mode, Workplace.SALARY_STAFF)

    def test_helpers(self):
        self.assertTrue(is_cyrillic_name('Технический отдел'))
        self.assertFalse(is_cyrillic_name('Technical'))
        self.assertEqual(parse_stavka('1', '25'), Decimal('1.25'))
        self.assertIsNone(parse_stavka('1', '75'))

    def test_stavka_uses_comma(self):
        seat = Workplace.objects.filter(title_uz='Bosh vrach').first()
        self.assertEqual(seat.stavka_display, '1,00')

    def test_edit_vacant_workplace(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        response = self.client.post(
            reverse('hr_workplace_edit', args=[seat.id]),
            {
                'department_id': str(seat.department_id),
                'classifier_title': 'Bosh hamshira',
                'title_uz': 'Bosh hamshira',
                'stavka_whole': '1',
                'stavka_frac': '25',
                'salary_amount': '4500000',
                'count': '9',
            },
        )
        self.assertEqual(response.status_code, 302)
        seat.refresh_from_db()
        self.assertEqual(seat.title_uz, 'Bosh hamshira')
        self.assertEqual(seat.stavka, Decimal('1.25'))
        self.assertEqual(seat.salary_mode, Workplace.SALARY_AMOUNT)
        listing = self.client.get(f"{reverse('hr_employees')}?dept={seat.department_id}")
        self.assertContains(listing, 'Bo‘lim nomini qidirish')
        self.assertContains(listing, reverse('hr_workplace_edit', args=[seat.id]))

    def test_payroll_tab_opens_summary(self):
        page = self.client.get(reverse('hr_payroll'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Maosh hisoblash / tabel')
        self.assertContains(page, 'Maosh jami hisobi')
        self.assertContains(page, 'Tabel')
        self.assertContains(page, 'JShDS forma')


class HireFlowTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()

    def start(self, mode='paper', **extra):
        data = dict(UZ_PERSON, hire_mode=mode)
        data.update(extra)
        return self.client.post(reverse('hr_hire', args=[self.seat.id]), data)

    def test_paper_hire_flow_creates_documents(self):
        self.assertEqual(self.start().status_code, 302)
        self.client.post(reverse('hr_hire_contract', args=[self.seat.id]), {'action': 'accept_privacy'})
        save = self.client.post(
            reverse('hr_hire_contract', args=[self.seat.id]),
            {
                'contract_number': '55',
                'contract_date': '10.11.2026',
                'indefinite': 'on',
                'end_date': '',
                'contract_type': 'main',
                'start_date': '10.11.2026',
                'stavka': '1.00',
                'order_number': '12-K',
                'order_date': '10.11.2026',
            },
        )
        self.assertEqual(save.status_code, 302)
        emp_card = Employee.objects.get(pinfl='35555555555551')
        self.assertEqual(save.url, reverse('hr_employee_card', args=[emp_card.pk]) + '?tab=docs')
        self.seat.refresh_from_db()
        self.assertEqual(self.seat.status, Workplace.STATUS_OCCUPIED)
        emp = Employee.objects.get(pinfl='35555555555551')
        self.assertTrue(HrOrder.objects.filter(number='12-K').exists())
        kinds = set(emp.documents.values_list('kind', flat=True))
        self.assertEqual(kinds, {'contract', 'order_hire'})

    def test_paper_order_before_contract_rejected(self):
        self.start()
        self.client.post(reverse('hr_hire_contract', args=[self.seat.id]), {'action': 'accept_privacy'})
        response = self.client.post(
            reverse('hr_hire_contract', args=[self.seat.id]),
            {
                'contract_number': '1',
                'contract_date': '10.11.2026',
                'indefinite': 'on',
                'contract_type': 'main',
                'start_date': '10.11.2026',
                'stavka': '1.00',
                'order_number': 'X',
                'order_date': '09.11.2026',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'oldin bo‘lishi mumkin emas')

    def test_foreign_resident_requires_passport_and_country(self):
        response = self.start(
            citizenship='foreign',
            foreign_status='resident',
            passport_series='',
            passport_number='',
            country='',
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pasport seriyasi va raqamini kiriting')
        self.assertContains(response, 'Fuqaroligi (davlat)')

    def test_foreign_stateless_without_passport_is_ok(self):
        response = self.start(
            citizenship='foreign',
            foreign_status='stateless',
            passport_series='',
            passport_number='',
            pinfl='41234567890123',
        )
        self.assertEqual(response.status_code, 302)

    def test_foreign_nonresident_paper_hire(self):
        response = self.start(
            citizenship='foreign',
            foreign_status='nonresident',
            passport_series='A123',
            passport_number='9988776',
            country='Rossiya',
            pinfl='41234567890123',
        )
        self.assertEqual(response.status_code, 302)
        self.client.post(reverse('hr_hire_contract', args=[self.seat.id]), {'action': 'accept_privacy'})
        self.client.post(
            reverse('hr_hire_contract', args=[self.seat.id]),
            {
                'contract_number': '9', 'contract_date': '10.11.2026', 'indefinite': 'on',
                'contract_type': 'main', 'start_date': '10.11.2026', 'stavka': '1.00',
                'order_number': 'F-1', 'order_date': '10.11.2026',
            },
        )
        emp = Employee.objects.get(pinfl='41234567890123')
        self.assertEqual(emp.foreign_status, 'nonresident')
        self.assertEqual(emp.country, 'Rossiya')
        self.assertEqual(emp.citizenship, 'foreign')


def step_post(key, form_type):
    """Minimal valid POST for every wizard step."""
    base = {'action': 'next'}
    day = {
        'day': ['Душанба', 'Сешанба'],
        'day_from': ['09:00', '09:00'],
        'day_to': ['18:00', '18:00'],
        'lunch_from': ['13:00', '13:00'],
        'lunch_to': ['14:00', '14:00'],
    }
    data = {
        'parties': {
            'number': 'E-1', 'region': 'Toshkent shahri', 'district': 'Yunusobod', 'date': today(),
            'org_name': '"TEST" MChJ', 'er_position': 'директори', 'er_fio': 'DIREKTOR TEST', 'ee_fio': 'XODIM TEST',
        },
        'general': {
            'department': 'Doktorlar', 'position': 'Bosh mikrobiolog', 'stavka': '1.00', 'basis': T.BASIS_MAIN,
            'term': 'indefinite', 'start_date': today(), 'probation': 'no',
        },
        'general_seasonal': {
            'department': 'Doktorlar', 'position': 'Bosh mikrobiolog', 'stavka': '1.00', 'basis': T.BASIS_MAIN,
            'labor_function': 'hamshira', 'seasonal_condition': 'kuz oylarida',
            'end_date': '01.01.2099', 'start_date': today(),
        },
        'emp_duties': {'rights_extra': ['qo‘shimcha huquq'], 'duties_extra': []},
        'er_duties': {},
        'schedule': dict(day, hours_mode='normal', shift_type='daily', week_days='2', week_hours='16'),
        'schedule_remote': dict(day, hours_mode='normal', week_days='2', week_hours='16'),
        'worktime': {
            'hours_mode': 'normal', 'day_from': '09:00', 'day_to': '18:00', 'lunch_from': '13:00', 'lunch_to': '14:00',
        },
        'pay': {'pay_method': 'fixed', 'pay_amount': '1365000', 'al_kind': [T.ALLOWANCE_GROUPS[0][1][0]], 'al_amount': ['100000']},
        'pay_unit': {'pay_unit': 'time', 'pay_amount': '1365000'},
        'vacation': {'leave_main': '21', 'leave_extra': '9'},
        'extra': {'extra_items': ['qo‘shimcha band']},
        'extra_remote': {
            'comm_channel': 'Telegram', 'report_channel': 'e-mail', 'report_time': 'har kuni 18:00',
            'equipment': 'noutbuk',
        },
        'extra_seasonal': {},
        'extra_micro': {
            'basis_mode': 'custom', 'b13_on_13.1': 'on', 'b13_text_13.1': 'KPI 80%',
            'duty_mode': 'rules', 'notice': 'бошқа', 'notice_other': '15 kun oldin',
            'sev_mode': 'yes', 'b16_on_16.2': 'on', 'b16_text_16.2': '500000',
            'comp_mode': 'yes', 'b17_on_17.1': 'on', 'b17_text_17.1': '300000',
        },
        'requisites': {
            'ee_fio_req': 'XODIM TEST', 'ee_passport': 'AA1234567', 'er_req_fio': 'DIREKTOR TEST',
            'er_org': '"TEST" MChJ', 'er_tin': '123456789',
            'ee_x_key': ['Hisob'], 'ee_x_val': ['8600'],
        },
    }
    base.update(data[key])
    return base


class EContractWizardTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        self.client.post(
            reverse('hr_hire', args=[self.seat.id]),
            dict(UZ_PERSON, hire_mode='electronic'),
        )

    def run_wizard(self, form_type):
        picker = self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': form_type})
        self.assertEqual(picker.status_code, 302)
        keys = STEP_KEYS[form_type]
        for i, key in enumerate(keys, 1):
            page = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, i]))
            self.assertEqual(page.status_code, 200, f'GET step {i} {key}')
            resp = self.client.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, form_type))
            self.assertEqual(resp.status_code, 302, f'POST step {i} {key}: {getattr(resp, "context", None) and resp.context.get("errors")}')
        return keys

    def test_picker_lists_four_types_and_disabled_fifth(self):
        response = self.client.get(reverse('hr_hire_eform', args=[self.seat.id]))
        self.assertContains(response, 'namunaviy shakli')
        self.assertContains(response, 'Masofadan turib')
        self.assertContains(response, 'Mavsumiy')
        self.assertContains(response, 'Mikrofirmalar')
        self.assertContains(response, 'Yangilanish jarayonida')

    def test_all_four_forms_complete_and_send(self):
        for form_type in (1, 2, 3, 4):
            seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
            self.seat = seat
            self.client.post(
                reverse('hr_hire', args=[seat.id]),
                dict(
                    UZ_PERSON,
                    hire_mode='electronic',
                    pinfl=f'3011122334455{form_type}',
                    passport_number=f'700000{form_type}',
                ),
            )
            self.run_wizard(form_type)
            preview = self.client.get(reverse('hr_econtract_preview', args=[seat.id]))
            self.assertEqual(preview.status_code, 200)
            self.assertContains(preview, 'сон меҳнат шартномаси')
            pdf = self.client.get(reverse('hr_econtract_pdf', args=[seat.id]))
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.content.startswith(b'%PDF'))
            sent = self.client.post(
                reverse('hr_econtract_preview', args=[seat.id]),
                {'action': 'send', 'order_number': f'EB-{form_type}', 'order_date': today()},
            )
            self.assertEqual(sent.status_code, 302, f'form {form_type}')
            seat.refresh_from_db()
            self.assertEqual(seat.status, Workplace.STATUS_OCCUPIED)
            emp = Employee.objects.get(pinfl=f'3011122334455{form_type}')
            contract = emp.current_contract
            self.assertEqual(contract.form_type, form_type)
            self.assertEqual(contract.mode, 'electronic')
            self.assertEqual(set(emp.documents.values_list('kind', flat=True)), {'contract', 'order_hire'})

    def test_step_order_is_enforced(self):
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        response = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 5]))
        self.assertEqual(response.status_code, 302)
        preview = self.client.get(reverse('hr_econtract_preview', args=[self.seat.id]))
        self.assertEqual(preview.status_code, 302)

    def test_order_date_before_contract_date_blocked(self):
        self.run_wizard(1)
        response = self.client.post(
            reverse('hr_econtract_preview', args=[self.seat.id]),
            {'action': 'send', 'order_number': 'X-1', 'order_date': '01.01.2000'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'oldin bo‘lishi mumkin emas')
        self.assertFalse(Employee.objects.filter(pinfl=UZ_PERSON['pinfl']).exists())

    def test_ishbay_requires_text_and_amount_required_for_fixed(self):
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        # walk to pay step (6)
        for i, key in enumerate(STEP_KEYS[1][:5], 1):
            self.client.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, 1))
        response = self.client.post(
            reverse('hr_econtract_step', args=[self.seat.id, 6]),
            {'action': 'next', 'pay_method': 'piece', 'piece_text': ''},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'bo‘sh qolishi mumkin emas')
        response = self.client.post(
            reverse('hr_econtract_step', args=[self.seat.id, 6]),
            {'action': 'next', 'pay_method': 'fixed', 'pay_amount': ''},
        )
        self.assertContains(response, 'Summani kiriting')

    def test_remote_hides_piece_rate(self):
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 2})
        for i, key in enumerate(STEP_KEYS[2][:5], 1):
            self.client.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, 2))
        page = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 6]))
        self.assertNotContains(page, 'Ишбай')

    def test_reset_clears_step(self):
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        self.client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), step_post('parties', 1))
        resp = self.client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), {'action': 'reset'})
        self.assertEqual(resp.status_code, 302)
        page = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 2]))
        self.assertEqual(page.status_code, 302)  # step 1 no longer done

    def test_contract_text_builder(self):
        for form_type in (1, 2, 3, 4):
            d = default_data(form_type, self.seat, dict(UZ_PERSON), 'E-1')
            d.update({'labor_function': 'x', 'seasonal_condition': 'y', 'end_date': '01.01.2099',
                      'comm_channel': 'a', 'report_channel': 'b', 'report_time': 'c', 'equipment': 'd',
                      'pay_amount': '1000000'})
            blocks = build_contract_blocks(form_type, d)
            self.assertEqual(blocks[0]['t'], 'title')
            self.assertEqual(blocks[-1]['t'], 'req')
            self.assertTrue(render_pdf('t', blocks).startswith(b'%PDF'))

    def test_apply_step_date_and_probation_rules(self):
        d = default_data(1, self.seat, dict(UZ_PERSON), 'E-1')

        from django.http import QueryDict
        q = QueryDict(mutable=True)
        q.update({'department': 'D', 'position': 'P', 'stavka': '1.00', 'basis': T.BASIS_MAIN,
                  'term': 'fixed', 'end_date': '01.01.2020', 'start_date': '01.01.2025', 'probation': 'yes'})
        errors = apply_step('general', q, d, 1)
        self.assertTrue(any('oldin' in e for e in errors))
        self.assertTrue(any('Sinov' in e for e in errors))



import tempfile

_MEDIA = tempfile.mkdtemp(prefix='fa_test_media_')


@override_settings(MEDIA_ROOT=_MEDIA)
class EmployeeCardTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        self.client.post(reverse('hr_hire', args=[self.seat.id]), dict(UZ_PERSON, hire_mode='paper'))
        self.client.post(reverse('hr_hire_contract', args=[self.seat.id]), {'action': 'accept_privacy'})
        self.client.post(
            reverse('hr_hire_contract', args=[self.seat.id]),
            {
                'contract_number': '77', 'contract_date': '10.11.2026', 'indefinite': 'on',
                'contract_type': 'main', 'start_date': '10.11.2026', 'stavka': '1.00',
                'order_number': 'BY-900', 'order_date': '10.11.2026',
            },
        )
        self.emp = Employee.objects.get(pinfl=UZ_PERSON['pinfl'])
        self.url = reverse('hr_employee_card', args=[self.emp.id])

    def card_form(self, **over):
        data = {
            'action': 'save', 'active_tab': 'personal',
            'last_name': 'Karimova', 'first_name': 'Dilnoza', 'middle_name': 'Aziz qizi',
            'birth_date': '12.03.1992', 'gender': 'female',
            'passport_series': 'AA', 'passport_number': '7654321', 'pinfl': '35555555555551',
            'phone': '+998901112233', 'email': '', 'address': 'Toshkent',
            'department_id': str(self.seat.department_id), 'stavka': '1.00', 'salary_amount': '5000000',
            'contract_number': '77', 'contract_date': '10.11.2026', 'indefinite': 'on',
            'contract_type': 'main', 'start_date': '10.11.2026', 'order_number': 'BY-900', 'order_date': '10.11.2026',
            'hours_mode': 'normal', 'week_days': '5', 'week_hours': '40', 'leave_main': '21', 'leave_extra': '3',
        }
        data.update(over)
        return data

    def test_card_opens_with_all_tabs(self):
        page = self.client.get(self.url)
        self.assertEqual(page.status_code, 200)
        for label in ('Shaxsiy ma’lumotlar', 'Aloqa ma’lumotlari', 'Ish joyi', 'Mehnat shartnomasi',
                      'Ish rejimi va ta’til', 'Hujjatlar', 'Ishdan bo‘shatish'):
            self.assertContains(page, label)

    def test_list_view_link_goes_to_card(self):
        page = self.client.get(f"{reverse('hr_employees')}?dept={self.seat.department_id}")
        self.assertContains(page, self.url)

    def test_save_updates_everything(self):
        resp = self.client.post(self.url, self.card_form(phone='+998933334455', leave_extra='5'))
        self.assertEqual(resp.status_code, 302)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.phone, '+998933334455')
        contract = self.emp.current_contract
        self.assertEqual(contract.data['leave_extra'], '5')
        self.seat.refresh_from_db()
        self.assertEqual(self.seat.salary_amount, Decimal('5000000'))

    def test_save_validation(self):
        resp = self.client.post(self.url, self.card_form(pinfl='123', order_date='01.01.2020'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'JShShIR')
        self.assertContains(resp, 'oldin bo‘lishi mumkin emas')

    def test_upload_download_and_delete_document(self):
        up = self.client.post(
            self.url,
            {'action': 'upload', 'title': 'Diplom', 'file': SimpleUploadedFile('diplom.pdf', b'%PDF-1.4 test')},
        )
        self.assertEqual(up.status_code, 302)
        doc = EmployeeDocument.objects.get(title='Diplom')
        dl = self.client.get(reverse('hr_document_download', args=[doc.id]))
        self.assertEqual(dl.status_code, 200)
        self.assertEqual(b''.join(dl.streaming_content), b'%PDF-1.4 test')
        dl.close()
        bad = self.client.post(self.url, {'action': 'upload', 'file': SimpleUploadedFile('virus.exe', b'x')})
        self.assertContains(bad, 'qo‘llab-quvvatlanmaydi')
        gone = self.client.post(reverse('hr_document_delete', args=[doc.id]))
        self.assertEqual(gone.status_code, 302)
        self.assertFalse(EmployeeDocument.objects.filter(pk=doc.pk).exists())

    def test_generated_docs_pdf_and_qr_verify(self):
        order = self.emp.documents.get(kind='order_hire')
        pdf = self.client.get(reverse('hr_document_download', args=[order.id]))
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        verify = self.client.get(reverse('hr_doc_verify', args=[order.token]))
        self.assertContains(verify, 'Hujjat haqiqiy')
        view = self.client.get(reverse('hr_document_view', args=[order.id]))
        self.assertEqual(view.status_code, 200)
        delete = self.client.post(reverse('hr_document_delete', args=[order.id]))
        self.assertEqual(delete.status_code, 302)
        self.assertTrue(EmployeeDocument.objects.filter(pk=order.pk).exists())

    def test_dismissal_flow(self):
        reason = T.DISMISSAL_REASONS[0]
        bad = self.client.post(
            self.url,
            {'action': 'dismiss', 'dismiss_date': '', 'order_number': '', 'order_date': '', 'reason': ''},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'bekor qilish sanasini kiriting')
        early = self.client.post(
            self.url,
            {'action': 'dismiss', 'dismiss_date': '01.01.2020', 'order_number': 'BY-1', 'order_date': today(), 'reason': reason},
        )
        self.assertContains(early, 'ish boshlangan sanadan oldin')
        ok = self.client.post(
            self.url,
            {'action': 'dismiss', 'dismiss_date': '20.11.2026', 'order_number': 'BY-901',
             'order_date': '20.11.2026', 'reason': reason},
        )
        self.assertEqual(ok.status_code, 302)
        self.emp.refresh_from_db()
        self.seat.refresh_from_db()
        self.assertEqual(self.emp.status, Employee.STATUS_DISMISSED)
        self.assertEqual(self.seat.status, Workplace.STATUS_VACANT)
        self.assertEqual(self.emp.current_contract.status, 'terminated')
        self.assertTrue(self.emp.documents.filter(kind='order_dismiss').exists())
        self.assertTrue(HrOrder.objects.filter(number='BY-901', order_type__icontains='bo‘shatish').exists())
        # card becomes read-only and the seat can be hired again
        page = self.client.get(self.url)
        self.assertContains(page, 'Ishdan bo‘shagan')
        self.assertNotContains(page, 'id="openDismiss"')
        again = self.client.post(self.url, self.card_form(phone='+99800'))
        self.assertEqual(again.status_code, 200)  # ignored, no redirect
        self.client.post(reverse('hr_hire', args=[self.seat.id]), dict(UZ_PERSON, pinfl='30999999999999', hire_mode='paper'))
        self.assertEqual(self.client.get(reverse('hr_hire_contract', args=[self.seat.id])).status_code, 200)

    @override_settings()
    def test_archive_rules(self):
        """Dismissed cards move to Arxiv immediately (HR3 T5)."""
        reason = T.DISMISSAL_REASONS[0]
        self.client.post(
            self.url,
            {'action': 'dismiss', 'dismiss_date': '20.11.2026', 'order_number': 'BY-902',
             'order_date': '20.11.2026', 'reason': reason},
        )
        self.emp.refresh_from_db()
        listing = self.client.get(f"{reverse('hr_employees')}?dept={self.seat.department_id}")
        self.assertNotContains(listing, f'{self.emp.last_name} {self.emp.first_name}')
        archive = self.client.get(reverse('hr_archive'))
        self.assertContains(archive, self.emp.last_name)
        self.assertContains(archive, 'Arxiv kartochkalar')

    def test_search_by_pinfl_finds_active_employee(self):
        page = self.client.get(reverse('hr_employees'), {'pinfl': UZ_PERSON['pinfl']})
        self.assertContains(page, 'Karimova')
        self.assertContains(page, self.url)


class Hr3PayrollAndArchiveTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()

    def test_payroll_sections_and_archive_year_mode(self):
        page = self.client.get(reverse('hr_payroll'))
        self.assertContains(page, 'Maosh jami hisobi')
        self.assertContains(page, 'Xodim ma’lumoti')
        self.assertContains(page, 'Kalendar')
        for section in ('employee', 'calendar', 'tabel', 'leave', 'sick', 'trip', 'bonus', 'aid', 'tax', 'deduct', 'jshds'):
            resp = self.client.get(reverse('hr_payroll'), {'section': section})
            self.assertEqual(resp.status_code, 200, section)
        archive = self.client.get(reverse('hr_payroll'), {'year': 'archive'})
        self.assertContains(archive, 'Arxivlangan hisob-kitoblar')
        self.assertContains(archive, 'Arxivda fayl yo‘q')  # no real payroll data yet
        from .models import PayrollRow

        PayrollRow.objects.create(
            year=2022, month=3, section='summary', employee=Employee.objects.first(), values={'paid': '1'}
        )
        archive = self.client.get(reverse('hr_payroll'), {'year': 'archive'})
        self.assertContains(archive, 'Yillik ZIPni yuklab olish')

    def test_department_tree_has_nested_children(self):
        page = self.client.get(reverse('hr_employees'))
        self.assertContains(page, 'Hamshiralar')
        self.assertContains(page, 'Tish doktorlar')
        self.assertContains(page, 'Arxiv kartochkalar')

    def test_pinfl_restore_keeps_same_card(self):
        from .doc_utils import create_employee_from_stored

        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        emp = create_employee_from_stored(
            seat,
            {
                'citizenship': 'uz',
                'passport_series': 'AA',
                'passport_number': '1111111',
                'pinfl': '35555555555999',
                'last_name': 'Testov',
                'first_name': 'Ali',
                'middle_name': '',
                'birth_date': '01.01.1990',
                'gender': 'male',
            },
            date(2024, 1, 1),
        )
        emp.status = Employee.STATUS_DISMISSED
        emp.dismissed_at = date(2025, 1, 1)
        emp.save()
        seat2 = Workplace.objects.filter(status=Workplace.STATUS_VACANT).exclude(pk=seat.pk).first()
        restored = create_employee_from_stored(
            seat2,
            {
                'citizenship': 'uz',
                'passport_series': 'AA',
                'passport_number': '1111111',
                'pinfl': '35555555555999',
                'last_name': 'Testov',
                'first_name': 'Ali',
                'middle_name': 'Yangilangan',
                'birth_date': '01.01.1990',
                'gender': 'male',
            },
            date(2026, 2, 1),
        )
        self.assertEqual(restored.pk, emp.pk)
        self.assertEqual(restored.status, Employee.STATUS_ACTIVE)
        self.assertEqual(restored.middle_name, 'Yangilangan')

    def test_econtract_preview_has_saqlash_and_disabled_kelishish(self):
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        self.client.post(
            reverse('hr_hire', args=[seat.id]),
            dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555777'),
        )
        self.client.post(reverse('hr_hire_eform', args=[seat.id]), {'form_type': 1})
        for i, key in enumerate(STEP_KEYS[1], 1):
            self.client.post(reverse('hr_econtract_step', args=[seat.id, i]), step_post(key, 1))
        preview = self.client.get(reverse('hr_econtract_preview', args=[seat.id]))
        self.assertContains(preview, 'Saqlash')
        self.assertContains(preview, 'Xodim bilan kelishish')
        self.assertContains(preview, 'Jarayonda')
        self.assertContains(preview, 'disabled')


class Hr2ExtrasTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()

    def test_lookup_finds_known_person_and_reports_unknown(self):
        found = self.client.get(reverse('hr_hire_lookup', args=[self.seat.id]), {'pinfl': '42005933100054'})
        data = found.json()
        self.assertTrue(data['found'])
        self.assertEqual(data['last_name'], 'Atajonova')
        self.assertEqual(data['birth_date'], '12.05.1990')
        missing = self.client.get(reverse('hr_hire_lookup', args=[self.seat.id]), {'pinfl': '11111111111111'})
        self.assertFalse(missing.json()['found'])
        empty = self.client.get(reverse('hr_hire_lookup', args=[self.seat.id]))
        self.assertFalse(empty.json()['found'])

    def test_wizard_defaults_come_from_org_profile_and_header_number_is_editable(self):
        self.client.post(
            reverse('hr_hire', args=[self.seat.id]),
            dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555552'),
        )
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        page = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 1]))
        self.assertContains(page, 'data-current="Urganch tumani"')
        self.assertContains(page, '<option value="Xorazm viloyati" selected>')
        self.client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), dict(step_post('parties', 1), region='Xorazm viloyati', district='Urganch tumani'))
        second = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 2]))
        self.assertContains(second, 'name="number_hdr"')
        self.client.post(
            reverse('hr_econtract_step', args=[self.seat.id, 2]),
            dict(step_post('general', 1), number_hdr='E-77'),
        )
        third = self.client.get(reverse('hr_econtract_step', args=[self.seat.id, 3]))
        self.assertContains(third, 'value="E-77"')

    def test_contract_salary_is_saved_on_seat(self):
        person = dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555553')
        self.client.post(reverse('hr_hire', args=[self.seat.id]), person)
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        for i, key in enumerate(STEP_KEYS[1], 1):
            self.client.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, 1))
        self.client.post(
            reverse('hr_econtract_preview', args=[self.seat.id]),
            {'action': 'send', 'order_number': 'BY-555', 'order_date': today()},
        )
        self.seat.refresh_from_db()
        self.assertEqual(self.seat.salary_mode, Workplace.SALARY_AMOUNT)
        self.assertEqual(self.seat.salary_amount, Decimal('1365000'))
        self.assertEqual(self.seat.salary_display, '1 365 000 so‘m')

    def test_single_hr_tab_bar(self):
        page = self.client.get(reverse('hr_employees'))
        self.assertNotContains(page, 'class="module-tabs"')
        self.assertNotContains(page, 'nav-children')
        self.assertContains(page, 'hr-mode-tabs')


class DraftAndSignTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = eri_client()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()

    def test_draft_survives_new_session_and_shows_in_list(self):
        self.client.post(
            reverse('hr_hire', args=[self.seat.id]),
            dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555554'),
        )
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 2})
        self.client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), step_post('parties', 2))
        self.client.post(
            reverse('hr_econtract_step', args=[self.seat.id, 2]),
            dict(step_post('general', 2), action='draft'),
        )
        # brand-new browser session: no cookies, the draft must come from the database
        fresh = eri_client()
        listing = fresh.get(f"{reverse('hr_employees')}?dept={self.seat.department_id}")
        self.assertContains(listing, 'Qoralamani davom ettirish')
        page = fresh.get(reverse('hr_econtract_step', args=[self.seat.id, 2]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'E-')
        start = fresh.get(reverse('hr_hire', args=[self.seat.id]))
        self.assertContains(start, 'value="35555555555554"')

    def test_discard_removes_draft(self):
        self.client.post(
            reverse('hr_hire', args=[self.seat.id]),
            dict(UZ_PERSON, hire_mode='paper', pinfl='35555555555555'),
        )
        self.assertTrue(HireDraft.objects.filter(workplace=self.seat).exists())
        response = self.client.post(reverse('hr_hire_discard', args=[self.seat.id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(HireDraft.objects.filter(workplace=self.seat).exists())
        start = self.client.get(reverse('hr_hire', args=[self.seat.id]))
        self.assertNotContains(start, 'value="35555555555555"')

    def test_finished_hiring_clears_draft_and_contract_can_be_signed(self):
        self.client.post(
            reverse('hr_hire', args=[self.seat.id]),
            dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555556'),
        )
        self.client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        for i, key in enumerate(STEP_KEYS[1], 1):
            self.client.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, 1))
        self.client.post(
            reverse('hr_econtract_preview', args=[self.seat.id]),
            {'action': 'send', 'order_number': 'BY-777', 'order_date': today()},
        )
        self.assertFalse(HireDraft.objects.filter(workplace=self.seat).exists())
        emp = Employee.objects.get(pinfl='35555555555556')
        doc = emp.documents.get(kind='contract')
        self.assertEqual(doc.status, 'Xodimga imzo uchun yuborilgan')
        card = self.client.get(reverse('hr_employee_card', args=[emp.id]))
        self.assertContains(card, 'Imzolandi')
        self.assertContains(card, 'Shartnomani ko‘rish')
        self.client.post(reverse('hr_document_sign', args=[doc.id]))
        doc.refresh_from_db()
        self.assertEqual(doc.status, 'Imzolangan')
        self.assertEqual(emp.current_contract.status, 'signed')
        card = self.client.get(reverse('hr_employee_card', args=[emp.id]))
        self.assertNotContains(card, 'Imzolangan deb belgilash')
