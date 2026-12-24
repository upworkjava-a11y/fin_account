"""Demo fixed-asset dataset. Idempotent."""

from datetime import date, datetime
from decimal import Decimal

from django.utils import timezone

from inventory.models import Nomenclature, StockBalance, Warehouse
from inventory.seed import ensure_demo

from .calc import life_months, money
from .models import (
    AssetCount,
    AssetCountLine,
    ConservationEvent,
    FixedAsset,
    LeaseContract,
    Modernization,
)
from .services import accounts_for, add_extra


def _wh(name, code):
    wh, _ = Warehouse.objects.get_or_create(code=code, defaults={'name': name, 'active': True})
    if wh.name != name:
        wh.name = name
        wh.active = True
        wh.save(update_fields=['name', 'active'])
    return wh


def _asset(**kwargs):
    inv = kwargs['inv_number']
    asset, created = FixedAsset.objects.get_or_create(inv_number=inv, defaults=kwargs)
    return asset


def ensure_assets_seed():
    ensure_demo()
    main = _wh('Asosiy ombor', 'OMB-01')
    _wh('2-ombor', 'OMB-04')
    if FixedAsset.objects.filter(inv_number='INV-0001').exists():
        return

    specs = [
        dict(
            inv_number='INV-0001', name='Ofis stoli', mxik='',
            asset_type='Binolar, inshootlar va uzatuvchi moslamalar',
            gl_account='0120', accum_account='0220', expense_account='9420',
            purchase_net=Decimal('420000000'), purchase_cost=Decimal('420000000'),
            gross_value=Decimal('420000000'), accumulated=Decimal('21000000'),
            residual=Decimal('399000000'), annual_rate=Decimal('5'),
            department='Ma’muriyat', mol_name='A. Karimov',
        ),
        dict(
            inv_number='INV-0002', name='Ishlab chiqarish stanogi', mxik='000000000000002',
            asset_type='Mashina va asbob-uskunalar',
            gl_account='0130', accum_account='0230', expense_account='2010',
            purchase_net=Decimal('120000000'), purchase_cost=Decimal('120000000'),
            modernization_total=Decimal('30000000'), gross_value=Decimal('150000000'),
            accumulated=Decimal('18000000'), residual=Decimal('132000000'),
            annual_rate=Decimal('15'), department='Ishlab chiqarish', mol_name='B. Rahimov',
        ),
        dict(
            inv_number='INV-0003', name='Noutbuk', mxik='000000000000003',
            asset_type='Kompyuter, periferiya va ma’lumotlarni qayta ishlash uskunalari',
            gl_account='0150', accum_account='0250', expense_account='9420',
            purchase_net=Decimal('15000000'), purchase_cost=Decimal('15000000'),
            gross_value=Decimal('15000000'), accumulated=Decimal('3000000'),
            residual=Decimal('12000000'), annual_rate=Decimal('20'),
            department='Xizmat ko‘rsatish', mol_name='D. Aliyev',
        ),
    ]
    remaining = {'INV-0001': 228, 'INV-0002': 80, 'INV-0003': 48}
    for spec in specs:
        spec.update({
            'vat_rate': Decimal('0'),
            'vat_mode': FixedAsset.VAT_CREDIT,
            'life_months': life_months(spec['annual_rate']),
            'remaining_months': remaining[spec['inv_number']],
            'method': 'To‘g‘ri chiziqli',
            'commissioned_on': date(2025, 12, 1),
            'purchase_date': date(2025, 11, 20),
            'status': FixedAsset.STATUS_ACTIVE,
            'source': 'EHF orqali xarid',
        })
        _asset(**spec)

    machine = FixedAsset.objects.get(inv_number='INV-0002')
    Modernization.objects.create(
        asset=machine, event_date=date(2023, 3, 18), name='Dvigatelni modernizatsiyalash',
        amount=Decimal('15000000'), added_months=6, act_number='OS-3/021',
        act_date=date(2023, 3, 18), confirmed=True,
    )
    Modernization.objects.create(
        asset=machine, event_date=date(2024, 11, 12), name='Boshqaruv tizimini yangilash',
        amount=Decimal('15000000'), added_months=6, act_number='OS-3/034',
        act_date=date(2024, 11, 12), confirmed=True,
    )
    ConservationEvent.objects.create(
        asset=machine, event_date=date(2026, 6, 10), action='start',
        order_number='45-son', reason='Vaqtincha foydalanilmaydi',
    )
    ConservationEvent.objects.create(
        asset=machine, event_date=date(2026, 9, 15), action='return',
        order_number='78-son', reason='Ishlab chiqarish tiklandi',
    )

    warehouse_rows = [
        ('INV-0004', 'Metallga ishlov berish stanogi', '000000000000001', '0710', '120000000', date(2026, 11, 5), main, 'A. Karimov'),
        ('INV-0005', 'Kompressor', '000000000000002', '0710', '36000000', date(2026, 11, 12), main, 'A. Karimov'),
        ('INV-0006', 'Payvandlash uskunasi', '000000000000003', '0720', '24000000', date(2026, 11, 18), Warehouse.objects.get(code='OMB-04'), 'B. Rahimov'),
    ]
    for inv, name, mxik, account, cost, when, wh, mol in warehouse_rows:
        _asset(
            inv_number=inv, name=name, mxik=mxik, asset_type='Mashina va asbob-uskunalar',
            gl_account=account, purchase_net=money(cost), purchase_cost=money(cost),
            gross_value=money(cost), residual=money(cost), vat_rate=Decimal('0'),
            purchase_date=when, warehouse=wh, mol_name=mol, status=FixedAsset.STATUS_WAREHOUSE,
            source='EHF orqali xarid',
        )

    _lease('LI-001', date(2026, 1, 1), date(2026, 1, 1), date(2026, 12, 31), False,
           'person', 'A. Karimov', '00000000000001', 'Bino', '000000000000001',
           Decimal('10000000'), 'jshds', Decimal('1200000'), Decimal('8800000'),
           'Ro‘yxatdan o‘tgan', 'active', False)
    _lease('LI-002', date(2026, 3, 1), date(2026, 3, 1), None, True,
           'company', 'Namuna Transport MCHJ', '000000002', 'Transport vositasi', '000000000000002',
           Decimal('5000000'), 'vat', Decimal('600000'), Decimal('5600000'),
           '', 'active', True)
    _lease('LI-003', date(2026, 1, 1), date(2026, 1, 1), date(2026, 9, 30), False,
           'company', 'Namuna Uskuna MChJ', '000000003', 'Uskuna', '000000000000003',
           Decimal('3000000'), '', Decimal('0'), Decimal('3000000'),
           '', 'closed', False)

    _count('AV-INV-001/2026', datetime(2026, 12, 11, 10, 0), 'Bosh ofis', 'A. Karimov',
           'B. Rahimov, D. Rahimova, S. Tursunov', '120000000', '118000000',
           'Inventar obyekti topilmadi', 'Aniqlanmagan', AssetCount.STATUS_CONFIRMED)
    open_count = _count('AV-INV-002/2026', datetime(2026, 12, 12, 10, 0), '1-sex', 'B. Usmonov',
                        'A. Karimov, G. Saidova', '85000000', '86500000',
                        'Hisobga olinmagan inventar', '', AssetCount.STATUS_OPEN)
    _count('AV-INV-003/2026', datetime(2026, 12, 14, 10, 0), '2-sex', 'Q. Normatov',
           'B. Rahimov, G. Saidova', '46000000', '46000000', '', '', AssetCount.STATUS_OPEN)
    _count('AV-INV-004/2026', datetime(2026, 12, 15, 10, 0), 'Servis bo‘limi', 'D. Xolmatova',
           'S. Tursunov, D. Rahimova', '0', '0', '', '', AssetCount.STATUS_CANCELLED)
    lines = [
        ('AV-0001', 'Noutbuk', '0847100100100000', 'Bosh ofis', '20400000', '1', '20400000', '0', '', 'A. Karimov', 'Yaxshi'),
        ('AV-0002', 'Printer', '000000000000002', '1-sex', '2000000', '0', '0', '-2000000', 'Obyekt topilmadi', 'B. Usmonov', 'Topilmadi'),
        ('AV-0003', 'Monitor', '000000000000003', 'Bosh ofis', '1800000', '1', '1800000', '0', '', 'A. Karimov', 'Yaxshi'),
    ]
    for inv, name, mxik, dept, book, qty, actual, diff, reason, mol, cond in lines:
        AssetCountLine.objects.create(
            count=open_count, inv_number=inv, name=name, mxik=mxik, department=dept,
            book_qty=Decimal('1'), book_amount=money(book), actual_qty=money(qty),
            actual_amount=money(actual), difference=money(diff), reason=reason,
            responsible=mol, condition=cond,
        )

    _asset(
        inv_number='AV-0012', name='Yuk avtomobili GAZ-53', mxik='000000000000001',
        asset_type='Transport vositalari', gl_account='0140', accum_account='0240',
        purchase_cost=Decimal('120000000'), gross_value=Decimal('120000000'),
        accumulated=Decimal('95000000'), residual=Decimal('25000000'),
        annual_rate=Decimal('20'), life_months=60, remaining_months=0,
        warehouse=main, mol_name='B. Rahimov', status=FixedAsset.STATUS_ARCHIVED,
        archive_act='AV-CH-014/2026', archive_date=date(2026, 12, 11),
        purchase_net=Decimal('120000000'),
    )
    for inv, act, when in (
        ('AV-0072', 'AV-CH-022/2026', date(2026, 12, 16)),
        ('AV-0042', 'AV-CH-017/2026', date(2026, 12, 16)),
    ):
        _asset(
            inv_number=inv, name='Metall dastgoh', mxik='000000000000004',
            asset_type='Mashina va asbob-uskunalar', gl_account='0130', accum_account='0230',
            purchase_cost=Decimal('38000000'), gross_value=Decimal('38000000'),
            accumulated=Decimal('38000000'), residual=Decimal('0'),
            annual_rate=Decimal('15'), life_months=80, remaining_months=0,
            warehouse=main, mol_name='B. Rahimov', status=FixedAsset.STATUS_ARCHIVED,
            archive_act=act, archive_date=when, purchase_net=Decimal('38000000'),
        )

    for name, unit, mxik, qty, cost in (
        ('Elektr dvigatel', 'dona', '085000000000001', '5', '4000000'),
        ('Boshqaruv bloki', 'dona', '085000000000002', '5', '2000000'),
        ('Qora metallolom', 'kg', '027000000000001', '0', '2000'),
        ('Ehtiyot qism', 'dona', '027000000000002', '0', '100000'),
    ):
        product, _ = Nomenclature.objects.get_or_create(
            name=name, defaults={'unit': unit, 'mxik': mxik, 'vat_rate': Decimal('0')},
        )
        StockBalance.objects.get_or_create(
            product=product, warehouse=main,
            defaults={'qty': money(qty), 'unit_cost': money(cost), 'total_cost': money(qty) * money(cost)},
        )


def _lease(number, cdate, start, end, indefinite, lessor, name, tax_id, ptype, mxik, amount, tax_kind, tax, payable, e_status, status, vat):
    LeaseContract.objects.get_or_create(number=number, defaults={
        'contract_date': cdate, 'start_date': start, 'end_date': end, 'indefinite': indefinite,
        'lessor_type': lessor, 'lessor_name': name, 'tax_id': tax_id, 'property_type': ptype,
        'mxik': mxik, 'monthly_amount': amount, 'tax_kind': tax_kind, 'tax_amount': tax,
        'payable': payable, 'e_status': e_status, 'status': status, 'vat_payer': vat,
        'vat_included': tax_kind == 'vat', 'department': 'Ma’muriyat', 'mol_name': 'D. Aliyev',
    })


def _count(number, when, dept, mol, members, book, actual, reason, guilty, status):
    aware = timezone.make_aware(when)
    obj, _ = AssetCount.objects.get_or_create(number=number, defaults={
        'counted_at': aware, 'departments': dept, 'mol_names': mol, 'members': members,
        'chair': members.split(',')[0].strip(), 'book_total': money(book),
        'actual_total': money(actual), 'difference': money(actual) - money(book),
        'reason': reason, 'guilty': guilty, 'status': status,
    })
    return obj
