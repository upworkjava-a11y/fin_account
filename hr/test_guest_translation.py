"""Guest restrictions, RU/EN text, the "№" rule and the inline required-field message."""

from django.test import TestCase
from django.urls import reverse

from core.testing import eri_client, guest_client

from . import contract_texts as T
from .contracts import STEP_KEYS
from .models import Department, Employee, HireDraft, Workplace, ensure_hr_seed
from .tests import UZ_PERSON, step_post, today


class GuestRestrictionTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()

    def test_guest_can_fill_but_not_send_electronic_contract(self):
        guest = guest_client()
        guest.post(reverse('hr_hire', args=[self.seat.id]),
                   dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555599'))
        guest.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})
        for i, key in enumerate(STEP_KEYS[1], 1):
            guest.post(reverse('hr_econtract_step', args=[self.seat.id, i]), step_post(key, 1))

        sent = guest.post(reverse('hr_econtract_preview', args=[self.seat.id]),
                          {'action': 'send', 'order_number': 'BY-801', 'order_date': today()})

        self.assertEqual(sent.status_code, 302)
        self.seat.refresh_from_db()
        self.assertEqual(self.seat.status, Workplace.STATUS_VACANT)
        self.assertFalse(Employee.objects.filter(pinfl='35555555555599').exists())
        self.assertTrue(HireDraft.objects.filter(workplace=self.seat).exists())
        page = guest.get(reverse('hr_econtract_preview', args=[self.seat.id]))
        self.assertContains(page, 'faqat ro‘yxatdan o‘tgan kompaniya foydalanuvchisi uchun')

    def test_guest_cannot_dismiss_employee(self):
        registered = eri_client()
        registered.post(reverse('hr_hire', args=[self.seat.id]),
                        dict(UZ_PERSON, hire_mode='paper', pinfl='35555555555597'))
        registered.post(reverse('hr_hire_contract', args=[self.seat.id]), {'action': 'accept_privacy'})
        registered.post(reverse('hr_hire_contract', args=[self.seat.id]), {
            'contract_number': '78', 'contract_date': today(), 'indefinite': 'on',
            'contract_type': 'main', 'start_date': today(), 'stavka': '1.00',
            'order_number': 'BY-902', 'order_date': today(),
        })
        emp = Employee.objects.get(pinfl='35555555555597')

        resp = guest_client().post(reverse('hr_employee_card', args=[emp.id]), {
            'action': 'dismiss', 'dismiss_date': today(), 'order_number': 'BY-950',
            'order_date': today(), 'reason': T.DISMISSAL_REASONS[0],
        })

        self.assertEqual(resp.status_code, 302)
        emp.refresh_from_db()
        self.assertTrue(emp.is_active)
        # control: the same request from a registered user does dismiss, so only the guest block stopped it
        eri_client().post(reverse('hr_employee_card', args=[emp.id]), {
            'action': 'dismiss', 'dismiss_date': today(), 'order_number': 'BY-951',
            'order_date': today(), 'reason': T.DISMISSAL_REASONS[0],
        })
        emp.refresh_from_db()
        self.assertFalse(emp.is_active)


class TranslationTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()

    def test_russian_interface_translates_hr_labels(self):
        ru = guest_client()
        ru.cookies['django_language'] = 'ru'
        page = ru.get(reverse('hr_employees'))
        self.assertContains(page, 'Поиск по названию отдела...')
        self.assertContains(page, 'Архив карточек →')
        self.assertNotContains(page, 'Bo‘lim nomini qidirish...')

    def test_english_interface_translates_hr_labels(self):
        en = guest_client()
        en.cookies['django_language'] = 'en'
        page = en.get(reverse('hr_employees'))
        self.assertContains(page, 'Card archive →')

    def test_uzbek_interface_is_unchanged(self):
        page = guest_client().get(reverse('hr_employees'))
        self.assertContains(page, 'Bo‘lim nomini qidirish...')

    def test_wizard_required_message_is_inline_and_translated(self):
        client = guest_client()
        client.post(reverse('hr_hire', args=[self.seat.id]),
                    dict(UZ_PERSON, hire_mode='electronic', pinfl='35555555555598'))
        client.post(reverse('hr_hire_eform', args=[self.seat.id]), {'form_type': 1})

        uz = client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), {'action': 'next'})
        self.assertContains(uz, 'Shartnoma raqami: Maydon bo‘sh qolishi mumkin emas.')
        self.assertContains(uz, 'hrFieldErrTpl')

        client.cookies['django_language'] = 'ru'
        ru = client.post(reverse('hr_econtract_step', args=[self.seat.id, 1]), {'action': 'next'})
        self.assertContains(ru, 'Номер договора: Поле не может быть пустым.')


class DepartmentNameTests(TestCase):
    def setUp(self):
        ensure_hr_seed()
        self.client = guest_client()

    def test_russian_department_name_may_contain_number_sign(self):
        response = self.client.post(reverse('hr_department_new'), {
            'parent_id': 'none', 'name_uz': 'Test bo‘lim №5', 'name_ru': 'Отдел № 5',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Department.objects.filter(name_ru='Отдел № 5').exists())
