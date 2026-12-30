"""Solishtirma dalolatnoma: registry, allocation, guest access, seed figures."""

from datetime import date
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import Workbook

from core.i18n_labels import get_labels
from core.testing import eri_client, guest_client
from ehf.models import Counterparty, Document
from payments.excel_io import BANK_HEADERS
from payments.models import BankLine, BankStatement, Contract, Invoice, ReconProfile, TaxDocument, TaxType
from payments.seed import ensure_recon_seed
from payments.services import allocate, discipline, prepare, registry_rows

DAY = date(2026, 12, 28)


def _artel():
    return Counterparty.objects.get(stir='301234567')


class ReconPagesTests(TestCase):
    def setUp(self):
        prepare()
        ensure_recon_seed()
        self.client = eri_client()
        self.artel = _artel()
        self.foyda = TaxType.objects.get(code='2')
        self.qqs = TaxType.objects.get(code='1')

    def test_home_and_old_urls_redirect(self):
        for url in (
            '/app/payments/',
            '/app/payments/tax-payments/',
            '/app/payments/tax-payments/create/',
            '/app/payments/reconciliation/tax/',
            '/app/payments/reconciliation/counterparties/',
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn('/app/payments/debts/', response['Location'])

    def test_sidebar_and_home_use_new_name(self):
        page = self.client.get(reverse('recon_debts'), {'date': '2026-12-28'})
        self.assertContains(page, 'Solishtirma dalolatnoma')
        self.assertNotContains(page, "To'lovlar va solishtirma")
        home = self.client.get(reverse('app_dashboard'))
        self.assertContains(home, 'Solishtirma dalolatnoma')
        labels = get_labels('ru')
        self.assertEqual(labels['mod_payments'], 'Акт сверки')
        self.assertEqual(get_labels('en')['mod_payments'], 'Reconciliation statement')

    def test_registry_seed_rows_and_footer(self):
        rows = registry_rows(DAY)
        artel_debit = next(r for r in rows if r['code'] == '301234567' and r['side'] == 'debitor')
        artel_credit = next(r for r in rows if r['code'] == '301234567' and r['side'] == 'kreditor')
        self.assertEqual(artel_debit['balance'], Decimal('35000000'))
        self.assertEqual(artel_debit['count'], 3)
        self.assertEqual(artel_credit['balance'], Decimal('8000000'))
        self.assertEqual(artel_credit['count'], 1)
        foyda = next(r for r in rows if r['kind'] == 'tax' and r['code'] == '2')
        qqs = next(r for r in rows if r['kind'] == 'tax' and r['code'] == '1')
        self.assertEqual(foyda['side'], 'kreditor')
        self.assertEqual(foyda['count'], 3)
        self.assertEqual(foyda['balance'], Decimal('5000000'))
        self.assertEqual(qqs['side'], 'debitor')
        self.assertEqual(qqs['balance'], Decimal('1200000'))
        page = self.client.get(reverse('recon_debts'), {'date': '2026-12-28'})
        self.assertContains(page, '35 000 000')
        self.assertContains(page, '5 000 000')
        debit = sum((r['balance'] for r in rows if r['side'] == 'debitor'), Decimal('0'))
        credit = sum((r['balance'] for r in rows if r['side'] == 'kreditor'), Decimal('0'))
        self.assertContains(page, f'{debit:,.0f}'.replace(',', ' '))
        self.assertContains(page, f'{credit:,.0f}'.replace(',', ' '))

    def test_date_changes_table_and_is_remembered(self):
        early = self.client.get(reverse('recon_debts'), {'date': '2026-01-02'})
        self.assertNotContains(early, 'EHF-150')
        later = self.client.get(reverse('recon_debts'))
        self.assertContains(later, 'value="2026-01-02"')
        again = self.client.get(reverse('recon_debts'), {'date': '2026-12-28'})
        self.assertContains(again, '35 000 000')

    def test_counterparty_details_match_mock_balances(self):
        credit = self.client.get(reverse('recon_cp_detail', args=[self.artel.pk]), {'side': 'kreditor', 'date': '2026-12-28'})
        self.assertContains(credit, 'EHF-206')
        self.assertContains(credit, '8 000 000')
        self.assertContains(credit, '8 kun')
        debit = self.client.get(reverse('recon_cp_detail', args=[self.artel.pk]), {'side': 'debitor', 'date': '2026-12-28'})
        self.assertContains(debit, 'EHF-150')
        self.assertContains(debit, '13 kun')
        self.assertContains(debit, '35 000 000')
        self.assertContains(debit, '230 000 000')

    def test_tax_details(self):
        credit = self.client.get(reverse('recon_tax_detail', args=[self.foyda.pk]), {'side': 'kreditor', 'date': '2026-12-28'})
        self.assertContains(credit, 'HS-001')
        self.assertContains(credit, 'QT-003')
        self.assertContains(credit, '5 000 000')
        debit = self.client.get(reverse('recon_tax_detail', args=[self.qqs.pk]), {'side': 'debitor', 'date': '2026-12-28'})
        self.assertContains(debit, 'Ortiqcha to‘lov')
        self.assertContains(debit, '1 200 000')

    def test_pdf_and_exports(self):
        pdf = self.client.get(reverse('recon_act_pdf', args=['cp', self.artel.pk]), {'side': 'debitor', 'date': '2026-12-28'})
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf['Content-Type'], 'application/pdf')
        self.assertIn('akt-sverka-301234567-20261228.pdf', pdf['Content-Disposition'])
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        export = self.client.get(reverse('recon_debts'), {'export': '1', 'date': '2026-12-28'})
        self.assertEqual(export.status_code, 200)
        self.assertIn('spreadsheetml', export['Content-Type'])

    def test_parties_split_and_classes(self):
        active = self.client.get(reverse('recon_parties'), {'show': 'active'})
        inactive = self.client.get(reverse('recon_parties'), {'show': 'inactive'})
        self.assertContains(active, 'Artel Electronics MChJ')
        self.assertNotContains(active, 'Baraka Tex Servis MChJ')
        self.assertContains(inactive, 'Baraka Tex Servis MChJ')
        self.assertNotContains(inactive, 'Artel Electronics MChJ')
        self.assertEqual(discipline(0), 'A')
        self.assertEqual(discipline(7), 'B')
        self.assertEqual(discipline(8), 'C')
        self.assertEqual(discipline(31), 'D')

    def test_guest_reads_and_cannot_write(self):
        guest = guest_client()
        for name in ('recon_debts', 'recon_parties'):
            self.assertEqual(guest.get(reverse(name)).status_code, 200)
        self.assertEqual(guest.get(reverse('recon_cp_detail', args=[self.artel.pk]), {'side': 'debitor'}).status_code, 200)
        self.assertEqual(guest.get(reverse('recon_tax_detail', args=[self.foyda.pk]), {'side': 'kreditor'}).status_code, 200)
        self.assertEqual(guest.get(reverse('recon_act_pdf', args=['tax', self.qqs.pk]), {'side': 'debitor'}).status_code, 200)
        blocked = guest.post(reverse('recon_opening_save'), {'subject': 'tax', 'side': 'kreditor'})
        self.assertEqual(blocked.status_code, 302)
        self.assertFalse(TaxDocument.objects.filter(number='GUEST-1').exists())
        upload = guest.post(reverse('recon_bank_upload'), {'period_to': '2026-12-29'})
        self.assertEqual(upload.status_code, 302)


class ReconWriteTests(TestCase):
    def setUp(self):
        prepare()
        ensure_recon_seed()
        self.client = eri_client()
        self.artel = _artel()

    def test_opening_tax_and_counterparty(self):
        tax = self.client.post(reverse('recon_opening_save'), {
            'subject': 'tax', 'side': 'kreditor', 'opening_date': '2026-01-01',
            'doc_date': '2025-12-15', 'doc_number': 'HS-900', 'doc_kind': 'Soliq hisoboti',
            'tax_name': 'Foyda solig‘i', 'tax_code': '2', 'amount': '2000000', 'row_side': 'kreditor',
        })
        self.assertEqual(tax.status_code, 302)
        self.assertTrue(TaxDocument.objects.filter(number='HS-900').exists())
        debit = self.client.post(reverse('recon_opening_save'), {
            'subject': 'tax', 'side': 'debitor', 'opening_date': '2026-01-01',
            'doc_date': '2025-12-16', 'doc_number': 'HS-901', 'doc_kind': 'Soliq hisoboti',
            'tax_name': 'QQS', 'tax_code': '1', 'amount': '300000', 'row_side': 'debitor',
        })
        self.assertEqual(debit.status_code, 302)
        missing = self.client.post(reverse('recon_opening_save'), {
            'subject': 'cp', 'side': 'debitor', 'name': 'Yangi', 'stir': '', 'director': '',
        })
        self.assertEqual(missing.status_code, 302)
        saved = self.client.post(reverse('recon_opening_save'), {
            'subject': 'cp', 'side': 'debitor', 'opening_date': '2026-01-01',
            'name': 'Yangi Savdo', 'stir': '300000001', 'director': 'A. A. Test',
            'contract_number': 'SH-Y-1', 'start': '2025-01-15', 'end': '2025-12-31',
            'contract_amount': '5000000', 'ehf_number': '', 'balance': '1500000', 'row_side': 'debitor',
        })
        self.assertEqual(saved.status_code, 302)
        self.assertTrue(Invoice.objects.filter(number='SH-Y-1-qoldiq', amount=Decimal('1500000')).exists())
        credit = self.client.post(reverse('recon_opening_save'), {
            'subject': 'cp', 'side': 'kreditor', 'opening_date': '2026-01-01',
            'name': 'Yangi Savdo', 'stir': '300000001', 'director': 'A. A. Test',
            'contract_number': 'SH-Y-2', 'contract_amount': '4000000',
            'ehf_number': 'EHF-Y-2', 'ehf_date': '2025-12-01', 'ehf_amount': '2000000',
            'paid': '500000', 'row_side': 'kreditor',
        })
        self.assertEqual(credit.status_code, 302)
        self.assertTrue(Invoice.objects.filter(number='EHF-Y-2', side='kreditor').exists())

    def test_opening_import_fills_session(self):
        book = Workbook()
        sheet = book.active
        sheet.append(['Qoldiq sanasi', 'Qarzdorlik turi', 'Hujjat sanasi', 'Hujjat raqami', 'Hujjat turi', 'Soliq nomi', 'Soliq kodi', 'Qoldiq'])
        sheet.append(['01.01.2026', 'Kreditor', '15.12.2025', 'HS-IMP', 'Soliq hisoboti', 'Foyda solig‘i', '2', 800000])
        buf = BytesIO()
        book.save(buf)
        upload = SimpleUploadedFile('qoldiq.xlsx', buf.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response = self.client.post(reverse('recon_opening_import'), {'subject': 'tax', 'file': upload})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session['recon_import']['rows'][0]['number'], 'HS-IMP')
        self.assertFalse(TaxDocument.objects.filter(number='HS-IMP').exists())

    def test_bank_upload_skips_duplicate_and_moves_date(self):
        book = Workbook()
        sheet = book.active
        sheet.append(BANK_HEADERS)
        sheet.append(['26.12.2026', 'P-900', 'Artel Electronics MChJ', '301234567', 'SH-045/2026', 'EHF-151', 1000000, 0, 'To‘lov', ''])
        buf = BytesIO()
        book.save(buf)
        payload = buf.getvalue()
        first = self.client.post(reverse('recon_bank_upload'), {
            'account': '20208000486684884001', 'period_from': '2026-12-26', 'period_to': '2026-12-26',
            'file': SimpleUploadedFile('one.xlsx', payload),
        })
        self.assertEqual(first.status_code, 302)
        second = self.client.post(reverse('recon_bank_upload'), {
            'account': '20208000486684884001', 'period_from': '2026-12-26', 'period_to': '2026-12-26',
            'file': SimpleUploadedFile('two.xlsx', payload),
        })
        self.assertEqual(second.status_code, 302)
        self.assertEqual(BankLine.objects.filter(doc_number='P-900').count(), 1)
        page = self.client.get(reverse('recon_debts'), {'date': '2026-12-28'})
        self.assertContains(page, '26.12.2026')
        paid = allocate(DAY)[0]
        invoice = Invoice.objects.get(counterparty=self.artel, number='EHF-151')
        self.assertEqual(paid[invoice.pk], Decimal('1000000'))

    def test_bank_payment_adds_to_opening_paid(self):
        cp = Counterparty.objects.create(name='Opening Pay', stir='300000555')
        contract = Contract.objects.create(counterparty=cp, number='SH-OP', date=date(2025, 1, 1), amount=Decimal('2000000'))
        invoice = Invoice.objects.create(
            counterparty=cp, contract=contract, side='debitor', number='EHF-OP',
            date=date(2025, 12, 1), amount=Decimal('2000000'), paid_before=Decimal('500000'), opening=True,
        )
        statement = BankStatement.objects.create(account='1', period_to=date(2026, 12, 25))
        BankLine.objects.create(
            statement=statement, date=date(2026, 12, 25), doc_number='P-OP', stir=cp.stir,
            invoice_number='EHF-OP', contract_number='SH-OP', incoming=Decimal('100000'),
        )
        paid = allocate(DAY)[0]
        self.assertEqual(paid[invoice.pk], Decimal('600000'))

    def test_allocation_order(self):
        cp = Counterparty.objects.create(name='Alloc MChJ', stir='300000777')
        contract = Contract.objects.create(counterparty=cp, number='SH-A', date=date(2026, 1, 1), amount=Decimal('100'))
        first = Invoice.objects.create(counterparty=cp, contract=contract, side='debitor', number='EHF-A', date=date(2026, 12, 1), amount=Decimal('1000'))
        second = Invoice.objects.create(counterparty=cp, contract=contract, side='debitor', number='EHF-B', date=date(2026, 12, 2), amount=Decimal('1000'))
        from payments.models import BankStatement
        statement = BankStatement.objects.create(account='1', period_to=date(2026, 12, 28))
        BankLine.objects.create(statement=statement, date=date(2026, 12, 10), doc_number='X1', stir=cp.stir,
                                invoice_number='EHF-B', contract_number='SH-A', incoming=Decimal('400'))
        BankLine.objects.create(statement=statement, date=date(2026, 12, 11), doc_number='X2', stir=cp.stir,
                                contract_number='SH-A', incoming=Decimal('100'))
        paid = allocate(DAY)[0]
        self.assertEqual(paid[second.pk], Decimal('400'))
        self.assertEqual(paid[first.pk], Decimal('100'))

    def test_add_edit_and_contract_save(self):
        added = self.client.post(reverse('recon_party_add'), {
            'residency': 'resident', 'name': 'Zarafshon Savdo MChJ', 'stir': '309246815',
            'director': 'Ismoilov Alisher Baxtiyorovich', 'phone': '+998 90 123 45 67',
            'kind': 'Yuridik shaxs', 'country': 'O‘zbekiston',
            'c_number': ['SH-001/2026', 'SH-002/2026'],
            'c_date': ['2026-01-10', '2026-02-15'],
            'c_end': ['2026-12-31', '2026-12-31'],
            'c_kind': ['Tovar yetkazib berish', 'Xizmat ko‘rsatish'],
            'c_amount': ['50000000', '20000000'],
            'c_currency': ['UZS', 'UZS'],
        })
        self.assertEqual(added.status_code, 302)
        cp = Counterparty.objects.get(stir='309246815')
        self.assertEqual(Contract.objects.filter(counterparty=cp).count(), 2)
        profile = ReconProfile.objects.get(counterparty=cp)
        edited = self.client.post(reverse('recon_party_edit', args=[profile.pk]), {
            'name': cp.name, 'stir': cp.stir, 'director': 'Ismoilov Alisher Baxtiyorovich',
            'residency': 'resident', 'country': 'O‘zbekiston', 'kind': 'Yuridik shaxs',
            'phone': ['+998 90 123 45 67', '+998 71 000 00 09'], 'primary': '1',
            'mfo': '00421', 'account': '20208000000000000009',
        })
        self.assertEqual(edited.status_code, 302)
        cp.refresh_from_db()
        self.assertEqual(cp.phone, '+998 71 000 00 09')
        contract = Contract.objects.get(counterparty=self.artel, number='SH-045/2026')
        invoice = Invoice.objects.get(counterparty=self.artel, number='EHF-151')
        saved = self.client.post(reverse('recon_party_contracts', args=[self.artel.pk]), {
            'contract_id': str(contract.pk),
            f'c{contract.pk}_number': contract.number,
            f'c{contract.pk}_date': '2026-01-15',
            f'c{contract.pk}_end': '2026-12-31',
            f'c{contract.pk}_amount': '100000000',
            f'c{contract.pk}_currency': 'UZS',
            f'c{contract.pk}_status': 'active',
            'invoice_id': str(invoice.pk),
            f'i{invoice.pk}_number': invoice.number,
            f'i{invoice.pk}_date': '2026-12-05',
            f'i{invoice.pk}_amount': '10000000',
            f'i{invoice.pk}_due': '2026-12-21',
            f'i{invoice.pk}_paid': '0',
            'new_invoice_contract': str(contract.pk),
            'new_invoice_side': 'debitor',
            'new_invoice_number': 'EHF-199',
            'new_invoice_date': '2026-12-20',
            'new_invoice_amount': '1000',
            'new_invoice_due': '2026-12-30',
        })
        self.assertEqual(saved.status_code, 302)
        invoice.refresh_from_db()
        self.assertEqual(invoice.due_date, date(2026, 12, 21))
        self.assertTrue(Invoice.objects.filter(number='EHF-199').exists())

    def test_signed_ehf_appears_and_draft_does_not(self):
        cp = Counterparty.objects.create(name='EHF Partner', stir='300000888', address='Toshkent')
        Document.objects.create(
            direction=Document.DIR_OUT, status=Document.ST_SIGNED, number='EHF-SIGN',
            doc_date=date(2026, 12, 10), counterparty=cp, stir=cp.stir,
            amount_with_vat=Decimal('2500000'), contract_number='SH-EHF',
        )
        Document.objects.create(
            direction=Document.DIR_OUT, status=Document.ST_DRAFT, is_draft=True, number='EHF-DRAFT',
            doc_date=date(2026, 12, 10), counterparty=cp, stir=cp.stir,
            amount_with_vat=Decimal('900000'),
        )
        prepare()
        self.assertTrue(Invoice.objects.filter(number='EHF-SIGN', ehf_document__isnull=False).exists())
        self.assertFalse(Invoice.objects.filter(number='EHF-DRAFT').exists())
        page = self.client.get(reverse('recon_debts'), {'date': '2026-12-28', 'q': 'EHF Partner'})
        self.assertContains(page, 'EHF Partner')
        self.assertContains(page, '2 500 000')
