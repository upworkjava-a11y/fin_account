from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.testing import guest_client

from .models import (
    ActivityType,
    DocStatus,
    Issue,
    IssueLine,
    Nomenclature,
    Receipt,
    ReceiptLine,
    StockBalance,
    Warehouse,
)
from .services import confirm_issue, confirm_receipt, next_number
from .seed import ensure_demo


class TmzPagesTests(TestCase):
    def setUp(self):
        ensure_demo()

    def test_guest_can_open_tabs(self):
        client = guest_client()
        for url in (
            '/app/inventory/',
            '/app/inventory/nomenclature/',
            '/app/inventory/balances/',
            '/app/inventory/receipts/',
            '/app/inventory/issues/',
            '/app/inventory/warehouses/',
            '/app/inventory/stocktakes/',
            '/app/inventory/movements/',
            '/app/inventory/receipts/new/',
            '/app/inventory/issues/new/?kind=sale',
        ):
            self.assertEqual(client.get(url).status_code, 200, url)

    def test_guest_cannot_confirm_receipt(self):
        client = guest_client()
        wh = Warehouse.objects.filter(active=True).first()
        resp = client.post('/app/inventory/receipts/new/', {
            'kind': 'cash',
            'receipt_date': '2026-12-11',
            'counterparty_name': 'Test',
            'warehouse': wh.pk,
            'line_product': 'Bolt M10',
            'line_qty': '1',
            'line_price': '1000',
            'line_warehouse': wh.pk,
            'action': 'confirm',
        })
        self.assertEqual(resp.status_code, 302)


class TmzKardexTests(TestCase):
    def setUp(self):
        self.act = ActivityType.objects.create(name='Savdo', is_default=True)
        self.wh = Warehouse.objects.create(code='T-01', name='Test ombor')
        self.product = Nomenclature.objects.create(name='Test tovar', unit='dona', item_type='goods')

    def test_receipt_increases_stock(self):
        r = Receipt.objects.create(
            number=next_number('KR'), receipt_date=date(2026, 12, 1), activity=self.act,
            warehouse=self.wh, counterparty_name='A',
        )
        ReceiptLine.objects.create(
            receipt=r, product=self.product, warehouse=self.wh,
            qty=Decimal('10'), price=Decimal('100'), unit_cost=Decimal('100'), total=Decimal('1000'),
        )
        confirm_receipt(r)
        bal = StockBalance.objects.get(product=self.product, warehouse=self.wh)
        self.assertEqual(bal.qty, Decimal('10.000'))
        self.assertEqual(r.status, DocStatus.CONFIRMED)

    def test_pending_activity_does_not_stock(self):
        r = Receipt.objects.create(
            number=next_number('KR'), receipt_date=date(2026, 12, 1), activity=None,
            warehouse=self.wh, counterparty_name='A',
        )
        ReceiptLine.objects.create(
            receipt=r, product=self.product, warehouse=self.wh,
            qty=Decimal('5'), price=Decimal('100'), unit_cost=Decimal('100'), total=Decimal('500'),
        )
        confirm_receipt(r)
        self.assertEqual(r.status, DocStatus.PENDING_ACTIVITY)
        self.assertFalse(StockBalance.objects.filter(product=self.product).exists())

    def test_issue_decreases_stock_and_ehf(self):
        r = Receipt.objects.create(
            number=next_number('KR'), receipt_date=date(2026, 12, 1), activity=self.act, warehouse=self.wh,
        )
        ReceiptLine.objects.create(
            receipt=r, product=self.product, warehouse=self.wh,
            qty=Decimal('10'), price=Decimal('100'), unit_cost=Decimal('100'), total=Decimal('1000'),
        )
        confirm_receipt(r)
        from django.utils import timezone
        issue = Issue.objects.create(
            number=next_number('CH'), issued_at=timezone.now(), kind=Issue.KIND_SALE,
            activity=self.act, warehouse=self.wh, counterparty_name='B', sale_type=Issue.SALE_EHF,
            total_sale=Decimal('560'), total_vat=Decimal('60'), total_cost=Decimal('500'),
        )
        IssueLine.objects.create(
            issue=issue, product=self.product, qty=Decimal('5'), unit_cost=Decimal('100'),
            sale_price=Decimal('100'), delivery=Decimal('500'), vat_amount=Decimal('60'), total=Decimal('560'),
        )
        confirm_issue(issue)
        bal = StockBalance.objects.get(product=self.product, warehouse=self.wh)
        self.assertEqual(bal.qty, Decimal('5.000'))
        self.assertIsNotNone(issue.ehf_document_id)
