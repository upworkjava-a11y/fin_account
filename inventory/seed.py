"""Demo seed for empty TMZ databases (idempotent)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from django.utils import timezone

from .models import (
    ActivityType,
    DocStatus,
    Issue,
    IssueLine,
    KardexLine,
    Nomenclature,
    Receipt,
    ReceiptLine,
    Warehouse,
)
from .services import confirm_issue, confirm_receipt, next_number


def ensure_demo():
    if ActivityType.objects.exists():
        return

    act_prod = ActivityType.objects.create(code='prod', name='Ishlab chiqarish', is_default=True)
    ActivityType.objects.create(code='trade', name='Savdo')

    wh_main = Warehouse.objects.create(
        code='OMB-01', name='Asosiy ombor', warehouse_type=Warehouse.TYPE_MAIN,
        address="Toshkent sh.", phone='+998 71 200 00 01',
        responsible_title='Ombor mudiri', active=True,
    )
    wh_fin = Warehouse.objects.create(
        code='OMB-02', name='Tayyor mahsulotlar ombori', warehouse_type=Warehouse.TYPE_FINISHED,
        address="Toshkent sh.", phone='+998 71 200 00 02',
        responsible_title='Ombor mudiri', active=True,
    )
    Warehouse.objects.create(
        code='OMB-03', name='1-sex', warehouse_type=Warehouse.TYPE_PRODUCTION,
        active=False,
    )

    products = [
        Nomenclature.objects.create(
            item_type=Nomenclature.TYPE_RAW, name='Metall profil', note='40x40 mm, 6 metrli',
            mxik='08417001001000000', sku='MP-4040', unit='kg', gl_account='1010',
            vat_rate=Decimal('12'), min_qty=Decimal('10'),
        ),
        Nomenclature.objects.create(
            item_type=Nomenclature.TYPE_GOODS, name="Yog'och taxta", note='30 mm',
            mxik='4407100000', sku='YT-30', unit='m³', gl_account='2910',
        ),
        Nomenclature.objects.create(
            item_type=Nomenclature.TYPE_FINISHED, name='Tayyor panel', note='',
            mxik='9403900000', sku='TP-01', unit='dona', gl_account='2810',
        ),
        Nomenclature.objects.create(
            item_type=Nomenclature.TYPE_SERVICE, name='Yetkazib berish xizmati',
            mxik='9960000000', sku='SRV-01', unit='xizmat', gl_account='9000',
        ),
        Nomenclature.objects.create(
            item_type=Nomenclature.TYPE_RAW, name='Bolt M10', mxik='7318150000',
            sku='BL-M10', unit='dona', gl_account='1010',
        ),
    ]

    # Opening-like receipt
    r = Receipt.objects.create(
        number=next_number('KR'),
        receipt_date=date(timezone.now().year, timezone.now().month, 1),
        kind=Receipt.KIND_EHF,
        status=DocStatus.DRAFT,
        activity=act_prod,
        counterparty_name='Metall Ta’minot MCHJ',
        stir='305551112',
        warehouse=wh_main,
        doc_number='EHF-148',
    )
    ReceiptLine.objects.create(
        receipt=r, product=products[0], warehouse=wh_main,
        qty=Decimal('100'), price=Decimal('20000'), vat_rate=Decimal('12'),
        vat_amount=Decimal('240000'), total=Decimal('2240000'), unit_cost=Decimal('20000'),
    )
    ReceiptLine.objects.create(
        receipt=r, product=products[1], warehouse=wh_main,
        qty=Decimal('7'), price=Decimal('100000'), vat_rate=Decimal('12'),
        vat_amount=Decimal('84000'), total=Decimal('784000'), unit_cost=Decimal('100000'),
    )
    r.total_net = Decimal('2700000')
    r.total_vat = Decimal('324000')
    r.total_gross = Decimal('3024000')
    r.save()
    confirm_receipt(r)

    # Pending activity receipt (simulates multi-activity gate)
    r2 = Receipt.objects.create(
        number=next_number('KR'),
        receipt_date=date(timezone.now().year, timezone.now().month, 5),
        kind=Receipt.KIND_EHF,
        status=DocStatus.PENDING_ACTIVITY,
        activity=None,
        counterparty_name='Namuna Savdo MCHJ',
        stir='301112233',
        warehouse=wh_main,
        doc_number='EHF-201',
        total_gross=Decimal('500000'),
    )
    ReceiptLine.objects.create(
        receipt=r2, product=products[4], warehouse=wh_main,
        qty=Decimal('50'), price=Decimal('10000'), total=Decimal('500000'), unit_cost=Decimal('10000'),
    )

    # Draft receipt
    Receipt.objects.create(
        number=next_number('KR'),
        receipt_date=date(timezone.now().year, timezone.now().month, 8),
        kind=Receipt.KIND_CASH,
        status=DocStatus.DRAFT,
        activity=act_prod,
        counterparty_name='Naqd yetkazib beruvchi',
        warehouse=wh_main,
        total_gross=Decimal('120000'),
    )

    # Sale issue
    iss = Issue.objects.create(
        number=next_number('CH'),
        issued_at=timezone.make_aware(datetime(timezone.now().year, timezone.now().month, 9, 14, 30)),
        kind=Issue.KIND_SALE,
        status=DocStatus.DRAFT,
        activity=act_prod,
        warehouse=wh_main,
        counterparty_name='Namuna Savdo MCHJ',
        stir='301112233',
        sale_type=Issue.SALE_EHF,
        total_cost=Decimal('200000'),
        total_sale=Decimal('280000'),
        total_vat=Decimal('30000'),
        total_profit=Decimal('50000'),
    )
    IssueLine.objects.create(
        issue=iss, product=products[0], qty=Decimal('10'),
        unit_cost=Decimal('20000'), markup_pct=Decimal('25'), sale_price=Decimal('25000'),
        delivery=Decimal('250000'), vat_rate=Decimal('12'), vat_amount=Decimal('30000'),
        total=Decimal('280000'),
    )
    confirm_issue(iss)

    # Keep a draft issue
    Issue.objects.create(
        number=next_number('CH'),
        issued_at=timezone.now(),
        kind=Issue.KIND_PRODUCTION,
        status=DocStatus.DRAFT,
        activity=act_prod,
        warehouse=wh_main,
        production_shop='1-sex',
        note='Buyurtma uchun xomashyo',
    )
