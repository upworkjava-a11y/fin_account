from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.testing import eri_client, guest_client
from inventory.models import StockBalance

from .calc import lease_totals, life_months, monthly_amount, sale_figures
from .labels import LABELS
from .models import AssetCount, FixedAsset, LeaseContract, Posting
from .seed import ensure_assets_seed
from .services import commission, confirm_modernization, post_month, start_conservation


class AssetModuleTests(TestCase):
    def setUp(self):
        ensure_assets_seed()

    def test_guest_can_open_tabs_and_cannot_save(self):
        client = guest_client()
        for url in (
            '/app/assets/',
            '/app/assets/intake/',
            '/app/assets/modernization/',
            '/app/assets/depreciation/',
            '/app/assets/disposal/',
            '/app/assets/leases/',
            '/app/assets/inventory/',
            '/app/assets/archive/',
        ):
            self.assertEqual(client.get(url).status_code, 200, url)
        asset = FixedAsset.objects.get(inv_number='INV-0004')
        resp = client.post(f'/app/assets/intake/{asset.pk}/commission/', {'annual_rate': '20'})
        self.assertEqual(resp.status_code, 302)
        asset.refresh_from_db()
        self.assertEqual(asset.status, FixedAsset.STATUS_WAREHOUSE)

    def test_registry_shows_commissioned_only(self):
        client = eri_client()
        html = client.get('/app/assets/?filters=1').content.decode()
        self.assertIn('Ofis stoli', html)
        self.assertNotIn('Metallga ishlov berish stanogi', html)
        self.assertIn('Holatnoma', html)
        self.assertIn('120 000 000', html)
        self.assertIn('102 000 000', html)
        self.assertIn('555 000 000', html)
        self.assertIn('513 000 000', html)

    def test_warehouse_then_commission(self):
        client = eri_client()
        resp = client.post('/app/assets/intake/new/', {
            'asset_type': 'Transport vositalari',
            'name': 'Yangi avtomobil',
            'inv_number': 'INV-0099',
            'mxik': '000000000000001',
            'purchase_net': '100000000',
            'vat_rate': '12',
            'vat_mode': 'credit',
            'extra_type': 'Transport va yetkazib berish xarajatlari',
            'extra_amount': '5000000',
            'extra_vat': '0',
            'extra_credit': '1',
            'action': 'warehouse',
            'mol_name': 'A. Karimov',
        })
        self.assertEqual(resp.status_code, 302)
        asset = FixedAsset.objects.get(inv_number='INV-0099')
        self.assertEqual(asset.status, FixedAsset.STATUS_WAREHOUSE)
        self.assertEqual(asset.purchase_cost, Decimal('105000000.00'))
        client.post(f'/app/assets/intake/{asset.pk}/commission/', {
            'department': 'Xizmat ko‘rsatish',
            'mol_name': 'A. Karimov',
            'annual_rate': '20',
            'expense_account': '9420',
            'commissioned_on': '2026-11-10',
        })
        asset.refresh_from_db()
        self.assertEqual(asset.status, FixedAsset.STATUS_ACTIVE)
        self.assertEqual(asset.remaining_months, 60)
        self.assertEqual(life_months(20), 60)

    def test_monthly_formula_and_finished_asset(self):
        self.assertEqual(monthly_amount(Decimal('399000000'), 228), Decimal('1750000.00'))
        self.assertEqual(monthly_amount(Decimal('132000000'), 80), Decimal('1650000.00'))
        self.assertEqual(monthly_amount(Decimal('12000000'), 48), Decimal('250000.00'))
        laptop = FixedAsset.objects.get(inv_number='INV-0003')
        laptop.remaining_months = 0
        laptop.residual = Decimal('0')
        laptop.accumulated = laptop.gross_value
        laptop.status = FixedAsset.STATUS_FINISHED
        laptop.save()
        self.assertEqual(monthly_amount(laptop.residual, laptop.remaining_months, finished=True), Decimal('0'))
        with self.assertRaises(ValueError):
            start_conservation(laptop, date(2026, 12, 1), '1', 'sinov')

    def test_conservation_and_month_post(self):
        machine = FixedAsset.objects.get(inv_number='INV-0002')
        start_conservation(machine, date(2026, 12, 1), '90-son', 'Sinov')
        machine.refresh_from_db()
        self.assertEqual(machine.status, FixedAsset.STATUS_CONSERVED)
        before = machine.remaining_months
        post_month(2026, 12)
        machine.refresh_from_db()
        self.assertEqual(machine.remaining_months, before)
        entry = machine.depreciation_entries.get(year=2026, month=12)
        self.assertEqual(entry.amount, Decimal('0'))

    def test_modernization_draft_does_not_change_and_confirm_does(self):
        client = eri_client()
        asset = FixedAsset.objects.get(inv_number='INV-0001')
        residual = asset.residual
        months = asset.remaining_months
        client.post(f'/app/assets/modernization/{asset.pk}/', {
            'draft': '1', 'mod_name': 'Sinov', 'mod_amount': '1000000', 'added_months': '2',
        })
        asset.refresh_from_db()
        self.assertEqual(asset.residual, residual)
        confirm_modernization(asset, [{'name': 'Sinov', 'amount': '1000000', 'date': date(2026, 12, 1)}], 2, 'OS-1', date(2026, 12, 2))
        asset.refresh_from_db()
        self.assertEqual(asset.residual, residual + Decimal('1000000'))
        self.assertEqual(asset.remaining_months, months + 2)

    def test_internal_transfer_stays_and_writeoff_archives(self):
        client = eri_client()
        desk = FixedAsset.objects.get(inv_number='INV-0001')
        client.post(f'/app/assets/disposal/{desk.pk}/', {
            'disposal_type': 'Bo‘limlararo ko‘chirish',
            'event_date': '2026-12-20',
            'to_department': 'Bosh ofis',
            'to_person': 'D. Aliyev',
            'reason': 'Ko‘chirish',
        })
        desk.refresh_from_db()
        self.assertEqual(desk.department, 'Bosh ofis')
        self.assertEqual(desk.status, FixedAsset.STATUS_ACTIVE)
        laptop = FixedAsset.objects.get(inv_number='INV-0003')
        client.post(f'/app/assets/disposal/{laptop.pk}/', {
            'disposal_type': 'Eskirish muddati tugagan',
            'event_date': '2026-12-20',
            'act_number': 'CH-009',
            'to_department': 'Asosiy ombor',
            'to_person': 'A. Karimov',
            'reason': 'Omborga',
        })
        laptop.refresh_from_db()
        self.assertEqual(laptop.status, FixedAsset.STATUS_ARCHIVED)

    def test_lease_tax_samples(self):
        vat = lease_totals('company', True, False, Decimal('10000000'), True, 'brutto')
        self.assertEqual(vat['payable'], Decimal('11200000.00'))
        person = lease_totals('person', False, False, Decimal('10000000'), False, 'brutto')
        self.assertEqual(person['payable'], Decimal('8800000.00'))
        yatt = lease_totals('yatt', False, False, Decimal('10000000'), False, 'brutto')
        self.assertEqual(yatt['payable'], Decimal('10000000.00'))
        self.assertEqual(yatt['tax'], Decimal('0'))
        client = eri_client()
        html = client.get('/app/assets/leases/new/').content.decode()
        self.assertIn('YaTT', html)
        self.assertIn('Bino / Ko‘chmas mulk', html)
        self.assertIn('Mebel / Texnika', html)

    def test_inventory_blind_and_confirmed_lock(self):
        client = eri_client()
        count = AssetCount.objects.get(number='AV-INV-002/2026')
        count.blind = True
        count.save(update_fields=['blind'])
        html = client.get(f'/app/assets/inventory/{count.pk}/').content.decode()
        self.assertNotIn('Hisob summa', html)
        confirmed = AssetCount.objects.get(number='AV-INV-001/2026')
        client.post(f'/app/assets/inventory/{confirmed.pk}/', {'action': 'save', 'order_ref': 'changed'})
        confirmed.refresh_from_db()
        self.assertNotEqual(confirmed.order_ref, 'changed')

    def test_registry_month_and_inventory_lines(self):
        client = eri_client()
        asset = FixedAsset.objects.get(inv_number='INV-0001')
        asset.commissioned_on = date(2026, 12, 15)
        asset.save(update_fields=['commissioned_on'])
        self.assertNotIn('INV-0001', client.get('/app/assets/?year=2026&month=6').content.decode())
        self.assertIn('INV-0001', client.get('/app/assets/?year=2026&month=12').content.decode())

        count = AssetCount.objects.get(number='AV-INV-002/2026')
        client.post(f'/app/assets/inventory/{count.pk}/', {
            'action': 'save', 'add_line': '1', 'line_inv': 'AV-0099', 'line_name': 'Printer',
            'members': ['D. Rahimova', 'S. Tursunov'], 'departments': ['1-sex'], 'mol_names': ['B. Usmonov'],
        })
        line = count.lines.get(inv_number='AV-0099')
        self.assertEqual(line.book_qty, 0)
        self.assertEqual(line.actual_qty, 1)
        html = client.get(f'/app/assets/inventory/{count.pk}/').content.decode()
        self.assertIn('<option selected>D. Rahimova</option>', html)
        self.assertIn('<option selected>S. Tursunov</option>', html)

        from io import BytesIO
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(['Inventar raqami', 'Nomi', 'MXIK', 'Bolim', 'Miqdor', 'Summa', 'Holati'])
        ws.append([line.inv_number, 'Printer', '', '1-sex', 1, 500000, 'Yaxshi'])
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        buf.name = 'inventar.xlsx'
        client.post(f'/app/assets/inventory/{count.pk}/', {'action': 'save', 'import_file': buf})
        line.refresh_from_db()
        self.assertEqual(line.actual_amount, Decimal('500000.00'))

        shortage = count.lines.exclude(inv_number='AV-0099').first()
        client.post(f'/app/assets/inventory/{count.pk}/', {
            'action': 'save', 'line_id': [shortage.pk],
            f'line_{shortage.pk}_actual_qty': '0', f'line_{shortage.pk}_actual_amount': '0',
            f'line_{shortage.pk}_reason': 'Obyekt topilmadi', f'line_{shortage.pk}_condition': 'Topilmadi',
            f'line_{line.pk}_actual_qty': '1', f'line_{line.pk}_actual_amount': '0',
        })
        count.refresh_from_db()
        self.assertIn('Obyekt topilmadi', count.reason)
        self.assertEqual(count.guilty, 'Aniqlanmagan')

    def test_archive_calculations_and_scrap_receipt(self):
        vat, total, profit = sale_figures(Decimal('30000000'), 12, Decimal('25000000'))
        self.assertEqual(profit, Decimal('5000000.00'))
        self.assertEqual(total, Decimal('33600000.00'))
        client = eri_client()
        gaz = FixedAsset.objects.get(inv_number='AV-0012')
        page = client.get(f'/app/assets/archive/{gaz.pk}/sale/')
        self.assertEqual(page.status_code, 200)
        free = client.post(f'/app/assets/archive/{gaz.pk}/free/', {
            'buyer': 'Navbahor Logistika MChJ',
            'stir': '309123456',
            'basis': 'buyruq',
            'market': '25000000',
            'vat_rate': '12',
            'act_date': '2026-12-21',
            'action': 'save',
        })
        self.assertEqual(free.status_code, 302)
        gaz_exit = gaz.archive_exits.get(kind='free')
        self.assertEqual(gaz_exit.amount, Decimal('28000000.00'))
        machine = FixedAsset.objects.get(inv_number='AV-0072')
        client.post(f'/app/assets/archive/{machine.pk}/return/', {
            'line_name': ['Elektr dvigatel', 'Boshqaruv bloki', 'Montaj xizmati'],
            'line_qty': ['1', '1', '1'],
            'line_price': ['4000000', '2000000', '1000000'],
            'line_unit': ['dona', 'dona', 'xizmat'],
            'life_months': '36',
            'department': '1-sex',
            'mol': 'A. Karimov',
            'expense_account': '2010',
            'act_date': '2026-12-21',
            'action': 'confirm',
        })
        machine.refresh_from_db()
        self.assertEqual(machine.status, FixedAsset.STATUS_ACTIVE)
        self.assertEqual(machine.residual, Decimal('7000000.00'))
        scrap = FixedAsset.objects.get(inv_number='AV-0042')
        before = StockBalance.objects.count()
        client.post(f'/app/assets/archive/{scrap.pk}/util/', {
            'scrap': '1',
            'scrap_warehouse': 'Asosiy ombor',
            'service_cost': '400000',
            'line_name': ['Qora metallolom', 'Ehtiyot qism'],
            'line_qty': ['150', '2'],
            'line_price': ['2000', '100000'],
            'line_unit': ['kg', 'dona'],
            'act_date': '2026-12-21',
            'action': 'confirm',
        })
        scrap.refresh_from_db()
        self.assertEqual(scrap.status, FixedAsset.STATUS_UTILIZED)
        self.assertGreaterEqual(StockBalance.objects.count(), before)

    def test_excel_export_and_upload(self):
        client = eri_client()
        export = client.get('/app/assets/?export=1')
        self.assertEqual(export.status_code, 200)
        self.assertIn('spreadsheet', export['Content-Type'])
        inventory = client.get('/app/assets/inventory/?export=1')
        self.assertEqual(inventory.status_code, 200)
        self.assertIn('spreadsheet', inventory['Content-Type'])
        from io import BytesIO
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(['Inventar raqami', 'Nomi', 'MXIK', 'Turi', 'Boshlangich', 'Yillik norma', 'Bolim', 'MOL', 'Holati'])
        ws.append(['INV-0777', 'Excel stol', '', 'Mebel va ofis jihozlari', 1000, 10, 'Ma’muriyat', 'A. Karimov', ''])
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        buf.name = 'reestr.xlsx'
        resp = client.post('/app/assets/registry/upload/', {'file': buf})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(FixedAsset.objects.filter(inv_number='INV-0777').exists())

    def test_language_strings(self):
        for lang in ('uz', 'ru', 'en'):
            self.assertTrue(LABELS[lang]['tab_archive'])
            self.assertTrue(LABELS[lang]['bulk_commission'])
        client = eri_client()
        client.cookies['django_language'] = 'ru'
        html = client.get('/app/assets/').content.decode()
        self.assertIn('Реестр основных средств', html)
        self.assertIn('Просмотр', html)
        self.assertIn('Поиск по названию', html)
