"""Platform-level checks: access gate, GET-only pages, bad query values, RU/EN labels."""

from django.test import TestCase
from django.urls import reverse

from core.testing import eri_client, guest_client

APP_URLS = [
    '/app/',
    '/app/organization/',
    '/app/tax/journal/',
    '/app/bank/turnover/',
    '/app/payments/tax-payments/',
    '/app/assets/',
    '/app/inventory/',
    '/app/ehf/',
    '/app/hr/',
]


class AppAccessTests(TestCase):
    def test_anonymous_visitor_is_sent_to_landing_page(self):
        for url in APP_URLS:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response['Location'], '/')

    def test_anonymous_visitor_sees_no_module_data(self):
        response = self.client.get('/app/ehf/')
        self.assertNotContains(response, 'ORIENT TRADE', status_code=302)

    def test_guest_can_open_modules(self):
        client = guest_client()
        for url in APP_URLS:
            with self.subTest(url=url):
                self.assertEqual(client.get(url).status_code, 200)

    def test_eri_user_can_open_modules(self):
        client = eri_client()
        for url in APP_URLS:
            with self.subTest(url=url):
                self.assertEqual(client.get(url).status_code, 200)

    def test_landing_and_login_stay_public(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/eri/').status_code, 200)
        self.assertEqual(self.client.get('/register/').status_code, 200)


class ReadOnlyPagesTests(TestCase):
    def test_demo_pages_reject_post(self):
        client = eri_client()
        for url in [
            '/app/ehf/outgoing/',
            '/app/payments/tax-payments/create/',
            '/app/organization/documents/',
            '/app/bank/archive/',
            '/app/inventory/movements/',
            '/app/assets/depreciation/',
            '/app/hr/archive/',
            '/app/hr/payroll/',
        ]:
            with self.subTest(url=url):
                self.assertEqual(client.post(url, {'x': '1'}).status_code, 405)

    def test_hr_list_ignores_non_numeric_department(self):
        response = eri_client().get(reverse('hr_employees'), {'dept': 'abc'})
        self.assertEqual(response.status_code, 200)

    def test_hr_list_ignores_non_numeric_department_filter(self):
        response = eri_client().get(reverse('hr_employees'), {'filter_dept': 'abc'})
        self.assertEqual(response.status_code, 200)

    def test_hr_department_form_rejects_bad_parent_id(self):
        response = eri_client().post(reverse('hr_department_new'), {
            'parent_id': 'abc', 'name_uz': 'Test bo‘lim', 'name_ru': 'Тестовый отдел',
        })
        self.assertIn(response.status_code, (200, 302))
        self.assertNotEqual(response.status_code, 500)


class LocalizedLabelsTests(TestCase):
    def test_ehf_incoming_tabs_follow_language(self):
        ru = eri_client()
        ru.cookies['django_language'] = 'ru'
        page = ru.get(reverse('ehf_incoming'))
        self.assertContains(page, 'Ожидает подписи')
        self.assertContains(page, 'Подписан')
        self.assertNotContains(page, 'Imzolanishi kutilmoqda')

    def test_ehf_contract_tabs_follow_language(self):
        en = eri_client()
        en.cookies['django_language'] = 'en'
        page = en.get(reverse('ehf_contracts'))
        self.assertContains(page, 'class="active">Active</a>')
        self.assertContains(page, '>Ended</a>')
        self.assertNotContains(page, 'status=active" class="active">Faol</a>')

    def test_tax_journal_tabs_follow_language(self):
        ru = eri_client()
        ru.cookies['django_language'] = 'ru'
        page = ru.get(reverse('tax_journal'), {'year': '2026'})
        self.assertContains(page, 'На проверке')
        self.assertContains(page, 'Принятые')
        self.assertNotContains(page, 'Tekshirish jarayonida')

    def test_uzbek_pages_are_unchanged(self):
        page = eri_client().get(reverse('ehf_incoming'))
        self.assertContains(page, 'Imzolanishi kutilmoqda')
        self.assertContains(page, 'Barchasi')
