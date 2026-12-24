"""Commissioning, depreciation, modernization, archive, and TMZ links."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from inventory.models import ActivityType, DocStatus, Issue, IssueLine, Nomenclature, Receipt, ReceiptLine, Warehouse
from inventory.services import confirm_issue, confirm_receipt, next_number

from .calc import extra_to_cost, initial_cost, life_months, money, monthly_amount, vat_of
from .models import (
    ArchiveExit,
    ArchiveLine,
    AssetMovement,
    ConservationEvent,
    DepreciationEntry,
    ExtraCost,
    FixedAsset,
    Modernization,
    Posting,
)

TYPE_ACCOUNTS = {
    'Yer': ('0110', '0210'),
    'Binolar, inshootlar va uzatuvchi moslamalar': ('0120', '0220'),
    'Binolar va inshootlar': ('0120', '0220'),
    'Mashina va asbob-uskunalar': ('0130', '0230'),
    'Mashina va uskunalar': ('0130', '0230'),
    'Transport vositalari': ('0140', '0240'),
    'Kompyuter, periferiya va ma’lumotlarni qayta ishlash uskunalari': ('0150', '0250'),
    'Kompyuter uskunalari': ('0150', '0250'),
    'Mebel va ofis jihozlari': ('0160', '0260'),
    'Ishchi va mahsuldor hayvonlar': ('0170', '0270'),
    'Boshqa asosiy vositalar': ('0190', '0290'),
    'Uskuna': ('0130', '0230'),
}

ASSET_TYPES = [
    'Yer',
    'Binolar, inshootlar va uzatuvchi moslamalar',
    'Mashina va asbob-uskunalar',
    'Transport vositalari',
    'Kompyuter, periferiya va ma’lumotlarni qayta ishlash uskunalari',
    'Mebel va ofis jihozlari',
    'Ishchi va mahsuldor hayvonlar',
    'Boshqa asosiy vositalar',
]

SHORT_TYPE = {
    'Binolar, inshootlar va uzatuvchi moslamalar': 'Binolar va inshootlar',
    'Mashina va asbob-uskunalar': 'Mashina va uskunalar',
    'Kompyuter, periferiya va ma’lumotlarni qayta ishlash uskunalari': 'Kompyuter uskunalari',
    'Mebel va ofis jihozlari': 'Mebel va ofis jihozlari',
}

SOURCES = [
    'EHF orqali xarid',
    'Import (BYuD orqali xarid)',
    'Onlayn-NKM cheki / Korporativ karta',
    'Jismoniy shaxsdan xarid',
    'Ustav kapitaliga ulush sifatida',
    'Tekinga (beg‘araz) olingan mulk',
    'O‘z kuchimiz bilan qurilgan / tayyorlangan',
    'Boshqa',
]

EXTRA_TYPES = [
    'Transport va yetkazib berish xarajatlari',
    'O‘rnatish, montaj va sozlash xarajatlari',
    'Bojxona bojlari va rasmiylashtirish',
    'Davlat ro‘yxati, kadastr va notarial yig‘imlar',
    'Vositachilik xizmat haqlari',
    'Axborot, maslahat va baholash',
    'Qaytarilmaydigan soliqlar va yig‘imlar',
    'Boshqa bevosita xarajatlar',
]

DISPOSAL_TYPES = [
    'Eskirish muddati tugagan',
    'Yaroqsiz holga kelgan',
    'Ma’nan eskirgan',
    'Bo‘limlararo ko‘chirish',
    'Boshqa sabab',
]

SEED_DEPARTMENTS = [
    'Ma’muriyat', 'Ishlab chiqarish', 'Xizmat ko‘rsatish', 'Bosh ofis',
    '1-sex', '2-sex', 'Servis bo‘limi',
]
SEED_PEOPLE = [
    'A. Karimov', 'B. Rahimov', 'D. Aliyev', 'B. Usmonov', 'D. Rahimova',
    'S. Tursunov', 'G. Saidova', 'Q. Normatov', 'D. Xolmatova',
]


def accounts_for(asset_type: str, warehouse=False):
    gl, accum = TYPE_ACCOUNTS.get(asset_type, ('0190', '0290'))
    if warehouse and asset_type in ('Uskuna', 'Mashina va asbob-uskunalar', 'Mashina va uskunalar'):
        gl = '0710'
    return gl, accum


def short_type(asset_type: str) -> str:
    return SHORT_TYPE.get(asset_type, asset_type)


def next_inv() -> str:
    n = 1
    for inv in FixedAsset.objects.filter(inv_number__startswith='INV-').values_list('inv_number', flat=True):
        tail = inv.split('-', 1)[-1]
        if tail.isdigit():
            n = max(n, int(tail) + 1)
    while FixedAsset.objects.filter(inv_number=f'INV-{n:04d}').exists():
        n += 1
    return f'INV-{n:04d}'


def refresh_cost(asset: FixedAsset):
    extra = sum((money(row.added_to_cost) for row in asset.extra_costs.all()), Decimal('0'))
    asset.extra_total = extra
    asset.vat_amount = vat_of(asset.purchase_net, asset.vat_rate)
    asset.purchase_cost = initial_cost(
        asset.purchase_net, asset.vat_amount, asset.vat_mode, asset.credit_percent, extra,
    )
    asset.gross_value = money(asset.purchase_cost + asset.modernization_total)
    asset.residual = money(asset.gross_value - asset.accumulated)
    if asset.residual < 0:
        asset.residual = Decimal('0')
    asset.save()


def add_extra(asset, cost_type, amount_net, vat_rate, credited, doc_number='', doc_date=None):
    vat_amount = vat_of(amount_net, vat_rate)
    row = ExtraCost.objects.create(
        asset=asset,
        cost_type=cost_type,
        doc_number=doc_number,
        doc_date=doc_date,
        amount_net=money(amount_net),
        vat_rate=money(vat_rate),
        vat_amount=vat_amount,
        vat_credited=credited,
        added_to_cost=extra_to_cost(amount_net, vat_amount, credited),
    )
    refresh_cost(asset)
    return row


def commission(asset: FixedAsset, department, mol_name, when, rate, expense_account):
    asset.department = department
    asset.mol_name = mol_name
    asset.commissioned_on = when
    asset.annual_rate = money(rate)
    asset.life_months = life_months(rate)
    asset.remaining_months = asset.life_months
    asset.expense_account = expense_account or '9420'
    gl, accum = accounts_for(asset.asset_type)
    asset.gl_account = gl
    asset.accum_account = accum
    asset.method = asset.method or 'To‘g‘ri chiziqli'
    asset.status = FixedAsset.STATUS_ACTIVE
    asset.gross_value = money(asset.purchase_cost + asset.modernization_total)
    asset.residual = money(asset.gross_value - asset.accumulated)
    asset.save()
    Posting.objects.create(
        asset=asset, kind='commission', event_date=when or date.today(),
        debit=asset.gl_account, credit='6010', amount=asset.gross_value,
        note='Ekspluatatsiyaga kiritish',
    )
    return asset


def mark_finished(asset: FixedAsset):
    if asset.remaining_months <= 0 or asset.residual <= 0:
        asset.remaining_months = 0
        asset.residual = Decimal('0')
        if asset.accumulated < asset.gross_value:
            asset.accumulated = asset.gross_value
        if asset.status in (FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED):
            asset.status = FixedAsset.STATUS_FINISHED
        asset.save()


def preview_month(asset: FixedAsset, year: int, month: int):
    entry = asset.depreciation_entries.filter(year=year, month=month, posted=True).first()
    if entry:
        return {
            'monthly': entry.amount,
            'accumulated': entry.opening_accumulated,
            'residual': entry.opening_residual,
            'remaining': entry.opening_remaining,
            'posted': True,
        }
    later = asset.depreciation_entries.filter(posted=True).filter(
        models_q_after(year, month)
    ).order_by('year', 'month').first()
    if later:
        return {
            'monthly': later.amount,
            'accumulated': later.opening_accumulated,
            'residual': later.opening_residual,
            'remaining': later.opening_remaining,
            'posted': False,
        }
    finished = asset.status == FixedAsset.STATUS_FINISHED or asset.remaining_months <= 0
    conserved = asset.status == FixedAsset.STATUS_CONSERVED
    return {
        'monthly': monthly_amount(asset.residual, asset.remaining_months, conserved, finished),
        'accumulated': asset.accumulated,
        'residual': asset.residual,
        'remaining': asset.remaining_months,
        'posted': False,
    }


def models_q_after(year, month):
    from django.db.models import Q
    return Q(year__gt=year) | Q(year=year, month__gt=month)


@transaction.atomic
def post_month(year: int, month: int):
    posted = []
    assets = FixedAsset.objects.filter(status__in=[
        FixedAsset.STATUS_ACTIVE, FixedAsset.STATUS_CONSERVED, FixedAsset.STATUS_FINISHED,
    ])
    for asset in assets:
        if asset.depreciation_entries.filter(year=year, month=month, posted=True).exists():
            continue
        snap = preview_month(asset, year, month)
        amount = snap['monthly']
        DepreciationEntry.objects.update_or_create(
            asset=asset, year=year, month=month,
            defaults={
                'amount': amount,
                'opening_residual': snap['residual'],
                'opening_accumulated': snap['accumulated'],
                'opening_remaining': snap['remaining'],
                'posted': True,
            },
        )
        if amount:
            asset.accumulated = money(asset.accumulated + amount)
            asset.residual = money(asset.gross_value - asset.accumulated)
            if asset.remaining_months:
                asset.remaining_months -= 1
            asset.save()
            Posting.objects.create(
                asset=asset, kind='depreciation', event_date=date(year, month, 1),
                debit=asset.expense_account or '9420', credit=asset.accum_account or '0220',
                amount=amount, note=f'Amortizatsiya {month:02d}.{year}',
            )
        mark_finished(asset)
        posted.append(asset)
    return posted


def confirm_modernization(asset, rows, added_months, act_number, act_date):
    total = Decimal('0')
    for row in rows:
        amount = money(row.get('amount'))
        if amount <= 0 and not row.get('name'):
            continue
        Modernization.objects.create(
            asset=asset,
            event_date=row.get('date') or date.today(),
            name=row.get('name') or 'Modernizatsiya',
            amount=amount,
            added_months=0,
            confirmed=True,
        )
        total += amount
    months = int(added_months or 0)
    if months or act_number:
        Modernization.objects.create(
            asset=asset,
            event_date=act_date or date.today(),
            name='Muddat qo‘shish',
            amount=Decimal('0'),
            added_months=months,
            act_number=act_number or '',
            act_date=act_date,
            confirmed=True,
        )
    if total == 0 and months == 0:
        return asset
    asset.modernization_total = money(asset.modernization_total + total)
    asset.gross_value = money(asset.purchase_cost + asset.modernization_total)
    asset.residual = money(asset.residual + total)
    asset.remaining_months = int(asset.remaining_months) + months
    if asset.status == FixedAsset.STATUS_FINISHED and asset.remaining_months > 0 and asset.residual > 0:
        asset.status = FixedAsset.STATUS_ACTIVE
    asset.save()
    Posting.objects.create(
        asset=asset, kind='modernization', event_date=act_date or date.today(),
        debit=asset.gl_account, credit='6010', amount=total, note='Modernizatsiya',
    )
    return asset


def start_conservation(asset, when, order_number, reason):
    if asset.status == FixedAsset.STATUS_FINISHED or asset.remaining_months <= 0:
        raise ValueError('Eskirish tugagan aktiv konservatsiyaga o‘tkazilmaydi.')
    ConservationEvent.objects.create(
        asset=asset, event_date=when, action=ConservationEvent.ACTION_START,
        order_number=order_number, reason=reason,
    )
    asset.status = FixedAsset.STATUS_CONSERVED
    asset.save(update_fields=['status', 'updated_at'])
    Posting.objects.create(
        asset=asset, kind='conservation', event_date=when, amount=Decimal('0'),
        note='Konservatsiyaga o‘tkazildi',
    )


def return_conservation(asset, when, order_number, reason):
    if asset.status != FixedAsset.STATUS_CONSERVED:
        raise ValueError('Aktiv konservatsiyada emas.')
    ConservationEvent.objects.create(
        asset=asset, event_date=when, action=ConservationEvent.ACTION_RETURN,
        order_number=order_number, reason=reason,
    )
    asset.status = FixedAsset.STATUS_ACTIVE
    asset.save(update_fields=['status', 'updated_at'])
    Posting.objects.create(
        asset=asset, kind='conservation', event_date=when, amount=Decimal('0'),
        note='Konservatsiyadan qaytarildi',
    )


def dispose(asset, data):
    kind = data.get('disposal_type')
    movement = AssetMovement.objects.create(
        asset=asset,
        kind=AssetMovement.KIND_TRANSFER if kind == 'Bo‘limlararo ko‘chirish' else AssetMovement.KIND_WRITEOFF,
        event_date=data['event_date'],
        disposal_type=kind,
        reason=data.get('reason') or '',
        act_number=data.get('act_number') or '',
        act_date=data.get('act_date'),
        assessed_value=money(data.get('assessed_value')),
        from_department=asset.department,
        to_department=data.get('to_department') or '',
        from_person=data.get('from_person') or asset.mol_name,
        to_person=data.get('to_person') or '',
    )
    if kind == 'Bo‘limlararo ko‘chirish':
        asset.department = data.get('to_department') or asset.department
        asset.mol_name = data.get('to_person') or asset.mol_name
        asset.save()
        return movement
    asset.status = FixedAsset.STATUS_ARCHIVED
    asset.archive_act = movement.act_number
    asset.archive_date = movement.event_date
    asset.assessed_value = movement.assessed_value
    if data.get('to_department'):
        wh = Warehouse.objects.filter(name=data['to_department']).first()
        if wh:
            asset.warehouse = wh
    if data.get('to_person'):
        asset.mol_name = data['to_person'].split('·')[0].strip()
    asset.save()
    Posting.objects.create(
        asset=asset, kind='writeoff', event_date=movement.event_date,
        debit=asset.accum_account, credit=asset.gl_account, amount=asset.gross_value,
        note=kind,
    )
    return movement


def _activity():
    return ActivityType.objects.filter(is_default=True).first() or ActivityType.objects.first()


def receive_scrap(warehouse, lines, when):
    activity = _activity()
    receipt = Receipt.objects.create(
        number=next_number('AV-TMZ'),
        receipt_date=when,
        kind=Receipt.KIND_OTHER,
        status=DocStatus.DRAFT,
        activity=activity,
        warehouse=warehouse,
        counterparty_name='Utilizatsiya',
        note='Asosiy vosita utilizatsiyasidan olingan TMZ',
    )
    total = Decimal('0')
    for line in lines:
        product, _ = Nomenclature.objects.get_or_create(
            name=line['name'],
            defaults={'mxik': line.get('mxik') or '', 'unit': line.get('unit') or 'dona', 'vat_rate': Decimal('0')},
        )
        qty = money(line.get('qty'))
        price = money(line.get('price'))
        ReceiptLine.objects.create(
            receipt=receipt, product=product, warehouse=warehouse,
            qty=qty, price=price, vat_rate=Decimal('0'), unit_cost=price, total=money(qty * price),
        )
        total += money(qty * price)
    receipt.total_net = total
    receipt.total_gross = total
    receipt.save()
    if activity:
        confirm_receipt(receipt)
    return receipt


def issue_materials(warehouse, lines, when):
    if not warehouse:
        return None
    activity = _activity()
    issue = Issue.objects.create(
        number=next_number('AV-MOD'),
        issued_at=timezone.make_aware(datetime.combine(when, datetime.min.time().replace(hour=12))),
        kind=Issue.KIND_PRODUCTION,
        status=DocStatus.DRAFT,
        activity=activity,
        warehouse=warehouse,
        counterparty_name='Asosiy vosita modernizatsiyasi',
    )
    created = False
    for line in lines:
        name = line.get('name') or ''
        if not name or line.get('unit') == 'xizmat':
            continue
        product = Nomenclature.objects.filter(name=name).first()
        if not product:
            continue
        IssueLine.objects.create(
            issue=issue, product=product, qty=money(line.get('qty')),
            unit_cost=money(line.get('price')),
        )
        created = True
    if not created:
        issue.delete()
        return None
    try:
        confirm_issue(issue)
    except Exception:
        issue.status = DocStatus.DRAFT
        issue.save(update_fields=['status'])
    return issue


def confirm_archive(exit_doc: ArchiveExit):
    asset = exit_doc.asset
    payload = exit_doc.payload or {}
    when = date.fromisoformat(payload.get('act_date') or date.today().isoformat())
    if exit_doc.kind == ArchiveExit.KIND_SALE:
        asset.status = FixedAsset.STATUS_SOLD
        note = 'Sotish'
    elif exit_doc.kind == ArchiveExit.KIND_FREE:
        asset.status = FixedAsset.STATUS_FREE
        note = 'Beg‘araz berish'
    elif exit_doc.kind == ArchiveExit.KIND_UTIL:
        asset.status = FixedAsset.STATUS_UTILIZED
        note = 'Utilizatsiya'
        if payload.get('scrap') and asset.warehouse_id:
            lines = [
                {'name': ln.name, 'mxik': ln.mxik, 'unit': ln.unit, 'qty': ln.qty, 'price': ln.price}
                for ln in exit_doc.lines.all()
            ]
            wh = Warehouse.objects.filter(pk=payload.get('warehouse_id')).first() or asset.warehouse
            if lines and wh:
                receive_scrap(wh, lines, when)
    else:
        note = 'Qayta ekspluatatsiya'
        new_value = money(exit_doc.amount)
        asset.purchase_cost = new_value
        asset.modernization_total = Decimal('0')
        asset.gross_value = new_value
        asset.accumulated = Decimal('0')
        asset.residual = new_value
        asset.department = payload.get('department') or asset.department
        asset.mol_name = payload.get('mol') or asset.mol_name
        asset.commissioned_on = when
        months = int(payload.get('life_months') or 0)
        asset.life_months = months
        asset.remaining_months = months
        asset.annual_rate = money(Decimal('1200') / Decimal(months)) if months else Decimal('0')
        asset.expense_account = payload.get('expense_account') or '2010'
        asset.status = FixedAsset.STATUS_ACTIVE
        asset.archive_act = ''
        issue_materials(asset.warehouse, [
            {'name': ln.name, 'unit': ln.unit, 'qty': ln.qty, 'price': ln.price}
            for ln in exit_doc.lines.all()
        ], when)
    asset.save()
    exit_doc.status = ArchiveExit.STATUS_CONFIRMED
    exit_doc.save(update_fields=['status', 'updated_at'])
    Posting.objects.create(
        asset=asset, kind=exit_doc.kind, event_date=when,
        amount=exit_doc.amount, note=note,
    )
    return exit_doc
