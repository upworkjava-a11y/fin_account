import base64
import json
from datetime import datetime, timedelta, timezone
from io import StringIO
from unittest import mock

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs7
from django.contrib.auth.hashers import MD5PasswordHasher, check_password
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from hr import contract_texts as T
from hr.models import Employee, Workplace, ensure_hr_seed
from hr.tests import UZ_PERSON, today

from .admin_login import client_ip


def signed_pkcs7(challenge, stir='305556789', pinfl='12345678901234', cn='RAHIMOV AZIZ'):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    name = x509.Name([
        x509.NameAttribute(x509.NameOID.COMMON_NAME, cn),
        x509.NameAttribute(x509.ObjectIdentifier('1.2.860.3.16.1.1'), stir),
        x509.NameAttribute(x509.ObjectIdentifier('1.2.860.3.16.1.2'), pinfl),
    ])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    der = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(challenge.encode('utf-8'))
        .add_signer(cert, key, hashes.SHA256())
        .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.Binary])
    )
    return base64.b64encode(der).decode('ascii')


class EriLoginTests(TestCase):
    def test_rsa_signature_opens_the_session(self):
        client = Client()
        challenge = client.get('/eri/challenge/').json()['challenge']
        response = client.post(
            '/eri/verify/',
            data=json.dumps({'pkcs7': signed_pkcs7(challenge)}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(client.session['eri_authenticated'])
        self.assertEqual(client.session['profile']['stir'], '305556789')
        self.assertEqual(client.session['profile']['company'], 'RAHIMOV AZIZ')

    def test_reused_challenge_is_rejected(self):
        client = Client()
        challenge = client.get('/eri/challenge/').json()['challenge']
        body = json.dumps({'pkcs7': signed_pkcs7(challenge)})
        self.assertEqual(client.post('/eri/verify/', data=body, content_type='application/json').status_code, 200)
        again = client.post('/eri/verify/', data=body, content_type='application/json')
        self.assertEqual(again.status_code, 400)
        self.assertEqual(again.json()['error'], 'challenge_expired')

    def test_different_challenge_is_rejected(self):
        client = Client()
        client.get('/eri/challenge/')
        response = client.post(
            '/eri/verify/',
            data=json.dumps({'pkcs7': signed_pkcs7('another-challenge')}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error'], 'challenge_mismatch')

    def test_login_page_lists_the_entry(self):
        response = Client().get('/eri/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'eri.js')


ADMIN_PASSWORD = 'Correct-Horse-9'
# MD5 keeps the tests fast; production hashes are PBKDF2 (see make_admin_hash).
ADMIN_SETTINGS = dict(
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
    ADMIN_LOGIN='dev',
    ADMIN_PASSWORD_HASH=MD5PasswordHasher().encode(ADMIN_PASSWORD, 'testsalt'),
)
MODULE_URLS = [
    'app_dashboard', 'org_main', 'tax_journal', 'bank_turnover', 'pay_history',
    'asset_registry', 'tmz_registry', 'ehf_incoming', 'hr_employees',
]


@override_settings(**ADMIN_SETTINGS)
class AdminLoginTests(TestCase):
    def setUp(self):
        cache.clear()

    def post_login(self, client, login='dev', password=ADMIN_PASSWORD):
        return client.post(reverse('admin_login'), {'login': login, 'password': password})

    def signed_in(self):
        client = Client()
        self.assertEqual(self.post_login(client).status_code, 302)
        return client

    def test_landing_page_has_the_admin_button(self):
        page = Client().get('/')
        self.assertContains(page, reverse('admin_login'))
        self.assertContains(page, 'Admin sifatida kirish')

    def test_login_page_opens_without_a_session(self):
        page = Client().get(reverse('admin_login'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="login"')
        self.assertContains(page, 'type="password"')

    def test_right_credentials_open_every_module_without_restriction(self):
        client = Client()
        response = self.post_login(client)
        self.assertRedirects(response, reverse('app_dashboard'), fetch_redirect_response=False)
        session = client.session
        self.assertTrue(session['is_admin'])
        self.assertTrue(session['eri_authenticated'])
        self.assertFalse(session['is_guest'])
        self.assertEqual(session['profile']['company'], 'FinAccount (Admin)')
        for name in MODULE_URLS:
            self.assertEqual(client.get(reverse(name)).status_code, 200, name)

    def test_admin_sees_no_guest_badge(self):
        page = self.signed_in().get(reverse('hr_employees'))
        self.assertNotContains(page, 'guest-badge')

    def test_admin_can_do_what_guests_are_blocked_from(self):
        ensure_hr_seed()
        seat = Workplace.objects.filter(status=Workplace.STATUS_VACANT).first()
        client = self.signed_in()
        client.post(reverse('hr_hire', args=[seat.id]), dict(UZ_PERSON, hire_mode='paper', pinfl='35555555555570'))
        client.post(reverse('hr_hire_contract', args=[seat.id]), {'action': 'accept_privacy'})
        client.post(reverse('hr_hire_contract', args=[seat.id]), {
            'contract_number': '90', 'contract_date': today(), 'indefinite': 'on',
            'contract_type': 'main', 'start_date': today(), 'stavka': '1.00',
            'order_number': 'BY-970', 'order_date': today(),
        })
        emp = Employee.objects.get(pinfl='35555555555570')
        seat.refresh_from_db()
        self.assertEqual(seat.status, Workplace.STATUS_OCCUPIED)

        client.post(reverse('hr_employee_card', args=[emp.id]), {
            'action': 'dismiss', 'dismiss_date': today(), 'order_number': 'BY-971',
            'order_date': today(), 'reason': T.DISMISSAL_REASONS[0],
        })
        emp.refresh_from_db()
        self.assertFalse(emp.is_active)

    def test_wrong_password_is_rejected_and_not_echoed(self):
        client = Client()
        response = self.post_login(client, password='wrong-pass-123')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Login yoki parol noto‘g‘ri.')
        self.assertNotContains(response, 'wrong-pass-123')
        self.assertFalse(client.session.get('is_admin'))
        self.assertEqual(client.get(reverse('hr_employees')).status_code, 302)

    def test_wrong_login_with_the_right_password_is_rejected(self):
        client = Client()
        response = self.post_login(client, login='someone')
        self.assertContains(response, 'Login yoki parol noto‘g‘ri.')
        self.assertFalse(client.session.get('is_admin'))

    def test_sign_in_is_off_when_nothing_is_configured(self):
        with override_settings(ADMIN_LOGIN='', ADMIN_PASSWORD_HASH=''):
            client = Client()
            response = self.post_login(client, login='', password='')
            self.assertContains(response, 'Admin orqali kirish sozlanmagan.')
            self.assertFalse(client.session.get('is_admin'))

    def test_sign_in_needs_the_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('admin_login'), {'login': 'dev', 'password': ADMIN_PASSWORD})
        self.assertEqual(response.status_code, 403)

    def test_too_many_failures_lock_the_address_even_for_the_right_password(self):
        client = Client()
        for _ in range(4):
            self.assertEqual(self.post_login(client, password='nope-nope-1').status_code, 200)
        fifth = self.post_login(client, password='nope-nope-1')
        self.assertEqual(fifth.status_code, 429)
        self.assertContains(fifth, '15 daqiqadan keyin', status_code=429)

        locked = self.post_login(client)
        self.assertEqual(locked.status_code, 429)
        self.assertFalse(client.session.get('is_admin'))

        cache.clear()  # the lock expires after ADMIN_LOGIN_LOCK_SECONDS
        self.assertEqual(self.post_login(client).status_code, 302)

    def test_a_good_sign_in_resets_the_failure_count(self):
        client = Client()
        for _ in range(3):
            self.post_login(client, password='nope-nope-1')
        self.assertEqual(self.post_login(client).status_code, 302)
        client.get(reverse('guest_exit'))
        for _ in range(4):
            self.assertEqual(self.post_login(client, password='nope-nope-1').status_code, 200)

    def test_sign_in_issues_a_new_session_id_and_a_limited_lifetime(self):
        client = Client()
        client.get(reverse('guest_enter'))
        before = client.session.session_key
        self.post_login(client)
        self.assertNotEqual(client.session.session_key, before)
        self.assertFalse(client.session['is_guest'])
        age = client.session.get_expiry_age()
        self.assertTrue(28000 < age <= 8 * 60 * 60, age)

    def test_exit_removes_admin_rights(self):
        client = self.signed_in()
        client.get(reverse('guest_exit'))
        self.assertFalse(client.session.get('is_admin'))
        self.assertEqual(client.get(reverse('hr_employees')).status_code, 302)

    def test_taking_the_guest_entry_drops_admin_rights(self):
        client = self.signed_in()
        client.get(reverse('guest_enter'))
        session = client.session
        self.assertFalse(session.get('is_admin'))
        self.assertTrue(session['is_guest'])

    def test_signed_in_admin_skips_the_form(self):
        client = self.signed_in()
        self.assertRedirects(client.get(reverse('admin_login')), reverse('app_dashboard'),
                             fetch_redirect_response=False)

    def test_russian_text(self):
        client = Client()
        client.cookies['django_language'] = 'ru'
        self.assertContains(client.get('/'), 'Войти как админ')
        self.assertContains(client.get(reverse('admin_login')), 'Вход администратора')
        wrong = self.post_login(client, password='nope-nope-1')
        self.assertContains(wrong, 'Неверный логин или пароль.')

    def test_proxy_address_uses_the_last_forwarded_entry(self):
        request = RequestFactory().get('/', HTTP_X_FORWARDED_FOR='9.9.9.9, 1.2.3.4', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(client_ip(request), '10.0.0.1')
        with override_settings(SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https')):
            self.assertEqual(client_ip(request), '1.2.3.4')


class MakeAdminHashTests(TestCase):
    def run_command(self, passwords, login='boss'):
        out = StringIO()
        with mock.patch('getpass.getpass', side_effect=passwords):
            call_command('make_admin_hash', '--login', login, stdout=out)
        return out.getvalue()

    def test_prints_a_hash_that_checks_out_and_never_the_password(self):
        output = self.run_command(['A-long-secret-12', 'A-long-secret-12'])
        self.assertIn('FINACCOUNT_ADMIN_LOGIN=boss', output)
        self.assertNotIn('A-long-secret-12', output)
        line = next(l for l in output.splitlines() if l.startswith('FINACCOUNT_ADMIN_PASSWORD_HASH='))
        encoded = line.split('=', 1)[1]
        self.assertTrue(check_password('A-long-secret-12', encoded))
        self.assertFalse(check_password('something-else-1', encoded))

    def test_short_or_mismatched_passwords_are_refused(self):
        with self.assertRaises(CommandError):
            self.run_command(['short', 'short'])
        with self.assertRaises(CommandError):
            self.run_command(['A-long-secret-12', 'A-long-secret-13'])
