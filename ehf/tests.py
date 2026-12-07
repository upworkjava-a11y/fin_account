from decimal import Decimal
from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from openpyxl import Workbook

from core.testing import eri_client

from .excel_io import headers_for, card_by_key
from .models import Document, LedgerEntry


class EhfModuleTests(TestCase):
    def setUp(self):
        self.client = eri_client()
        self.client.get(reverse('ehf_incoming'))

    def test_default_page_has_incoming_columns(self):
        page = self.client.get(reverse('ehf_incoming'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'EHF moduli')
        self.assertContains(page, 'Imzoingiz kutilmoqda')
        self.assertContains(page, 'QQS bilan summa')
        self.assertContains(page, 'Rouming ID')
        self.assertContains(page, 'disabled')

    def test_filter_by_stir(self):
        page = self.client.get(reverse('ehf_incoming'), {'q': '306350099'})
        self.assertContains(page, '306350099')
        self.assertNotContains(page, '307432166')

    def test_sort_toggle_changes_order(self):
        asc = self.client.get(reverse('ehf_incoming'), {'sort': 'number', 'order': 'asc', 'per': 50})
        desc = self.client.get(reverse('ehf_incoming'), {'sort': 'number', 'order': 'desc', 'per': 50})
        first_asc = asc.content.decode().find('IN-')
        first_desc = desc.content.decode().find('IN-')
        self.assertNotEqual(asc.content.find(b'IN-100'), desc.content.find(b'IN-100'))
        self.assertGreater(first_asc, 0)
        self.assertGreater(first_desc, 0)

    def test_download_disabled_until_a_row_is_chosen(self):
        empty = self.client.post(reverse('ehf_incoming'), {'selected': []})
        self.assertEqual(empty.status_code, 302)
        doc = Document.objects.filter(direction='in').first()
        ready = self.client.post(reverse('ehf_incoming'), {'selected': [doc.pk]})
        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready['Content-Type'], 'application/pdf')

    def test_draft_save_and_local_send(self):
        saved = self.client.post(reverse('ehf_create'), {
            'action': 'save',
            'kind': 'invoice',
            'number': 'QA-1',
            'buyer_name': 'QA MCHJ',
            'buyer_stir': '401112233',
            'line_name': ['Xizmat'],
            'line_unit': ['dona'],
            'line_qty': ['2'],
            'line_price': ['1000'],
            'line_rate': ['12'],
        })
        self.assertEqual(saved.status_code, 302)
        doc = Document.objects.get(number='QA-1')
        self.assertTrue(doc.is_draft)
        self.assertEqual(doc.amount_with_vat, Decimal('2240.00'))
        drafts = self.client.get(reverse('ehf_drafts'))
        self.assertContains(drafts, 'QA-1')
        sent = self.client.post(reverse('ehf_edit', args=[doc.pk]), {
            'action': 'send',
            'kind': 'invoice',
            'number': 'QA-1',
            'buyer_name': 'QA MCHJ',
            'buyer_stir': '401112233',
            'line_name': ['Xizmat'],
            'line_unit': ['dona'],
            'line_qty': ['2'],
            'line_price': ['1000'],
            'line_rate': ['12'],
        })
        self.assertRedirects(sent, reverse('ehf_outgoing'))
        doc.refresh_from_db()
        self.assertEqual(doc.status, Document.ST_WAIT_PARTNER)
        self.assertFalse(doc.is_draft)
        outgoing = self.client.get(reverse('ehf_outgoing'))
        self.assertContains(outgoing, 'QA-1')

    def test_excel_import_creates_two_documents(self):
        card = card_by_key('invoice')
        book = Workbook()
        sheet = book.active
        sheet.append(headers_for(card))
        for n in (1, 2):
            sheet.append([f'XL-{n}', '01.12.2026', 'SH-1', '01.11.2026', f'Excel {n}', f'50000000{n}',
                          '+998 90 000 00 0' + str(n), 'Tovar', 'dona', 1, 1000, 12])
        buf = BytesIO()
        book.save(buf)
        buf.seek(0)
        before = Document.objects.count()
        response = self.client.post(reverse('ehf_excel'), {'card': 'invoice', 'file': buf_file(buf)})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Document.objects.count(), before + 2)
        self.assertTrue(Document.objects.filter(number='XL-1', status=Document.ST_WAIT_PARTNER).exists())
        history = self.client.get(reverse('ehf_excel') + '?tab=history')
        self.assertContains(history, 'import.xlsx')

    def test_balance_topup_writes_a_transaction(self):
        self.client.get(reverse('ehf_balance'))
        before = LedgerEntry.balance()
        response = self.client.post(reverse('ehf_balance'), {
            'amount': '1500',
            'last4': '4242',
            'brand': 'Uzcard',
            'card_kind': 'personal',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(LedgerEntry.balance(), before + Decimal('1500.00'))
        page = self.client.get(reverse('ehf_balance') + '?tab=history')
        self.assertContains(page, 'Hisobni to‘ldirish (Jismoniy karta)')


def buf_file(buf):
    from django.core.files.uploadedfile import SimpleUploadedFile
    return SimpleUploadedFile(
        'import.xlsx',
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
