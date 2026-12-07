"""Local sample documents so the lists, tabs, and balance are usable before Didox exists."""

from datetime import date, datetime, timedelta
from decimal import Decimal

from django.utils import timezone

from organization.views import BANK_ACCOUNTS, ORG_DATA

from .models import Counterparty, Document, DocumentLine, LedgerEntry

PARTIES = [
    ('"URG‘ANCH DEZINFEKSIYA" MCHJ', '200816319', '+998 95 385-36-88'),
    ('"XORAZM SUV TA\'MINOTI" AJ', '2005135481', '+998 93 932-68-40'),
    ('"CENTER FOR DIGITAL TECHNOLOGY AND INNOVATION" AJ', '305831319', '+998 97 717-70-51'),
    ('"SPECIAL TEXNO SOFT" MCHJ', '306311564', '+998 71 200-30-50'),
    ('"TASHKENT PHARMA" MCHJ', '305998743', '+998 90 123-45-67'),
    ('"NAVOIY AGRO SERVIS" MCHJ', '307432166', '+998 97 555-77-66'),
    ('HUDUDIY ELEKTR TARMOQLARI AJ', '306350099', '+998 78 150-11-54'),
    ('DENTMED TECHNOLOGY MCHJ', '305635487', '+998 90 800-00-27'),
]


def org_profile():
    bank = BANK_ACCOUNTS[0]
    return {
        'name': ORG_DATA['name'],
        'stir': ORG_DATA['stir'],
        'oked': ORG_DATA['oked'],
        'address': 'Toshkent shahri',
        'bank': bank['bank'],
        'mfo': bank['mfo'],
        'account': bank['number'],
        'director': ORG_DATA['director'],
    }


def ensure_seed():
    if Document.objects.exists():
        return
    org = org_profile()
    parties = []
    for name, stir, phone in PARTIES:
        parties.append(Counterparty.objects.create(name=name, stir=stir, phone=phone, address='Toshkent shahri'))

    today = date.today()
    specs = []
    for i in range(12):
        specs.append(('in', Document.ST_SIGNED, False, i))
    for i in range(8):
        specs.append(('in', Document.ST_WAIT_SELF, False, 20 + i))
    specs.append(('in', Document.ST_REJECTED, False, 40))
    specs.append(('in', Document.ST_REJECTED, False, 41))
    specs.append(('in', Document.ST_CANCELLED, False, 42))
    specs.append(('in', Document.ST_SIGNED, True, 43))
    for i in range(4):
        specs.append(('out', Document.ST_SIGNED, False, 50 + i))
    specs.append(('out', Document.ST_WAIT_PARTNER, False, 60))
    specs.append(('out', Document.ST_WAIT_PARTNER, False, 61))
    specs.append(('out', Document.ST_WAIT_AGENT, False, 62))
    specs.append(('out', Document.ST_REJECTED, False, 63))
    specs.append(('out', Document.ST_REJECTED, False, 64))
    specs.append(('out', Document.ST_REJECTED, False, 65))
    specs.append(('out', Document.ST_CANCELLED, False, 66))

    kinds = [
        Document.KIND_INVOICE, Document.KIND_ACT, Document.KIND_POWER,
        Document.KIND_TTN, Document.KIND_HYBRID, Document.KIND_FREE,
    ]
    for index, (direction, status, trusted, n) in enumerate(specs):
        party = parties[index % len(parties)]
        net = Decimal(100000 + n * 13750)
        vat = (net * Decimal('0.12')).quantize(Decimal('0.01'))
        when = today - timedelta(days=n + 1)
        stamp = timezone.make_aware(datetime.combine(when, datetime.min.time()))
        kind = kinds[index % len(kinds)]
        prefix = 'HF' if direction == 'out' else 'IN'
        doc = Document.objects.create(
            direction=direction,
            kind=kind,
            status=status,
            is_draft=False,
            trusted=trusted,
            risk=Document.RISK_LOW,
            number=f'{prefix}-{100 + n}',
            doc_date=when,
            contract_number=f'SH-{10 + (n % 7)}',
            contract_date=when - timedelta(days=3),
            counterparty=party,
            counterparty_name=party.name,
            stir=party.stir,
            phone=party.phone,
            buyer_address=party.address,
            seller_name=org['name'],
            seller_stir=org['stir'],
            seller_address=org['address'],
            seller_bank=org['bank'],
            seller_mfo=org['mfo'],
            seller_account=org['account'],
            amount_wo_vat=net,
            vat_amount=vat,
            amount_with_vat=net + vat,
        )
        Document.objects.filter(pk=doc.pk).update(created_at=stamp, updated_at=stamp)

    for n, status in ((1, Document.ST_DRAFT), (2, Document.ST_DRAFT), (3, Document.ST_CANCELLED)):
        party = parties[0]
        when = today - timedelta(days=n)
        stamp = timezone.make_aware(datetime.combine(when, datetime.min.time()))
        doc = Document.objects.create(
            direction=Document.DIR_OUT,
            kind=Document.KIND_ACT if n == 2 else Document.KIND_INVOICE,
            status=status,
            is_draft=True,
            risk=Document.RISK_UNKNOWN,
            number=f'QR-{n}',
            doc_date=when,
            contract_number='091643',
            contract_date=date(today.year, 8, 27),
            counterparty=party,
            counterparty_name=party.name,
            stir=party.stir,
            phone=party.phone,
            seller_name=org['name'],
            seller_stir=org['stir'],
            seller_address=org['address'],
            seller_bank=org['bank'],
            seller_mfo=org['mfo'],
            seller_account=org['account'],
        )
        DocumentLine.objects.create(
            document=doc, position=1, name='Elektr energiyasi', unit='kVt·s',
            qty=Decimal('100'), price=Decimal('3752.49'), vat_rate=Decimal('12'),
        )
        doc.recalculate()
        doc.save(update_fields=['amount_wo_vat', 'vat_amount', 'amount_with_vat'])
        Document.objects.filter(pk=doc.pk).update(created_at=stamp, updated_at=stamp)

    if not LedgerEntry.objects.exists():
        LedgerEntry.objects.create(amount=Decimal('100000.00'), service_code='opening')
