"""Demo dataset for Solishtirma dalolatnoma. Idempotent."""

from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

from ehf.models import Counterparty

from .models import (
    SIDE_CREDIT,
    SIDE_DEBIT,
    BankLine,
    BankStatement,
    Contract,
    CounterpartyPhone,
    Invoice,
    ReconProfile,
    TaxDocument,
    TaxType,
)
from .services import ensure_tax_types, sync_counterparties

D = Decimal


def _party(name, stir, director, phone='', mfo='', account='', residency='resident', country='O‘zbekiston',
           foreign_id='', address='Toshkent shahri', extra_phones=()):
    cp, _ = Counterparty.objects.get_or_create(stir=stir or f'NR-{foreign_id or name[:10]}', defaults={'name': name})
    if cp.name != name:
        cp.name = name
    cp.phone = phone
    cp.mfo = mfo
    cp.account = account
    cp.address = address
    cp.save()
    profile, _ = ReconProfile.objects.update_or_create(counterparty=cp, defaults={
        'director': director, 'residency': residency, 'country': country, 'foreign_id': foreign_id,
        'kind': 'Yuridik shaxs',
    })
    profile.phones.all().delete()
    if phone:
        CounterpartyPhone.objects.create(profile=profile, number=phone, is_primary=True)
    for extra in extra_phones:
        CounterpartyPhone.objects.create(profile=profile, number=extra)
    return cp


def _contract(cp, number, start, end, amount, kind='Tovar yetkazib berish'):
    contract, _ = Contract.objects.update_or_create(counterparty=cp, number=number, defaults={
        'date': start, 'end_date': end, 'amount': D(amount), 'kind': kind, 'payment_term_days': 10,
    })
    return contract


def _invoice(cp, contract, side, number, when, amount, paid, due=None):
    Invoice.objects.update_or_create(counterparty=cp, number=number, side=side, defaults={
        'contract': contract, 'date': when, 'amount': D(amount), 'paid_before': D(0), 'due_date': due,
    })


def ensure_recon_seed():
    ensure_tax_types()
    sync_counterparties()
    if Contract.objects.filter(number='SH-045/2026').exists():
        return

    artel = _party('Artel Electronics MChJ', '301234567', 'A. A. Karimov', '+998 71 000 00 01', '00421',
                   '20208000000000000001', extra_phones=['+998 90 000 00 02'])
    # Debitor side: Artel owes us.
    c1 = _contract(artel, 'SH-045/2026', date(2026, 1, 15), date(2026, 12, 31), 100_000_000)
    c2 = _contract(artel, 'SH-078/2026', date(2026, 3, 10), date(2026, 12, 31), 80_000_000)
    c3 = _contract(artel, 'SH-091/2026', date(2026, 5, 20), date(2026, 12, 31), 50_000_000, 'Xizmat ko‘rsatish')
    _invoice(artel, c1, SIDE_DEBIT, 'EHF-150', date(2026, 12, 5), 15_000_000, 0, date(2026, 12, 15))
    _invoice(artel, c1, SIDE_DEBIT, 'EHF-151', date(2026, 12, 5), 10_000_000, 0, date(2026, 12, 20))
    _invoice(artel, c1, SIDE_DEBIT, 'EHF-148', date(2026, 12, 1), 15_000_000, 0, date(2026, 12, 15))
    _invoice(artel, c1, SIDE_DEBIT, 'EHF-142', date(2026, 12, 5), 10_000_000, 0, date(2026, 12, 15))
    _invoice(artel, c2, SIDE_DEBIT, 'EHF-160', date(2026, 11, 10), 30_000_000, 0, date(2026, 12, 31))
    _invoice(artel, c2, SIDE_DEBIT, 'EHF-161', date(2026, 11, 25), 30_000_000, 0, date(2026, 12, 31))
    _invoice(artel, c3, SIDE_DEBIT, 'EHF-170', date(2026, 11, 15), 20_000_000, 0, date(2026, 12, 31))
    _invoice(artel, c3, SIDE_DEBIT, 'EHF-171', date(2026, 12, 2), 20_000_000, 0, date(2026, 12, 31))
    # Kreditor side: we owe Artel.
    c4 = _contract(artel, 'SH-102/2026', date(2026, 11, 1), date(2027, 10, 31), 30_000_000)
    _invoice(artel, c4, SIDE_CREDIT, 'EHF-206', date(2026, 12, 5), 12_000_000, 0, date(2026, 12, 20))
    _invoice(artel, c4, SIDE_CREDIT, 'EHF-201', date(2026, 12, 1), 8_000_000, 0, date(2026, 12, 15))
    # Inactive contracts, fully paid.
    c5 = _contract(artel, 'SH-039/2025', date(2025, 9, 15), date(2025, 12, 31), 30_000_000)
    c6 = _contract(artel, 'SH-012/2025', date(2025, 1, 19), date(2025, 12, 31), 20_000_000)
    _invoice(artel, c5, SIDE_DEBIT, 'EHF-090', date(2025, 10, 1), 20_000_000, 0, date(2025, 10, 11))
    _invoice(artel, c6, SIDE_DEBIT, 'EHF-061', date(2025, 2, 3), 18_000_000, 0, date(2025, 2, 13))

    texno = _party('Texno Montaj MChJ', '309123456', 'S. B. Tursunov')
    t1 = _contract(texno, 'SH-TM-01/2026', date(2026, 2, 1), date(2026, 12, 31), 12_000_000, 'Xizmat ko‘rsatish')
    _invoice(texno, t1, SIDE_DEBIT, 'EHF-TM-1', date(2026, 12, 20), 4_000_000, 0, date(2026, 12, 30))

    glob = _party('Global Trade GmbH', '', 'Hans Mueller', residency='nonresident', country='Germaniya',
                  foreign_id='DE811907980', address='Berlin')
    g1 = _contract(glob, 'GT-2026-07', date(2026, 7, 1), date(2027, 6, 30), 25_000_000)
    _invoice(glob, g1, SIDE_CREDIT, 'INV-GT-11', date(2026, 12, 22), 5_000_000, 0, date(2027, 1, 15))

    baraka = _party('Baraka Tex Servis MChJ', '307456123', 'M. S. Aliyev')
    b1 = _contract(baraka, 'SH-BT-03/2026', date(2026, 3, 1), date(2026, 9, 30), 15_000_000, 'Xizmat ko‘rsatish')
    b2 = _contract(baraka, 'SH-BT-05/2026', date(2026, 5, 1), date(2026, 11, 30), 9_000_000)
    _invoice(baraka, b1, SIDE_DEBIT, 'EHF-BT-7', date(2026, 9, 1), 6_000_000, 0, date(2026, 9, 11))
    _invoice(baraka, b2, SIDE_DEBIT, 'EHF-BT-9', date(2026, 11, 2), 3_000_000, 0, timezone.localdate() - timedelta(days=18))

    navbahor = _party('Navbahor Savdo MChJ', '308654321', '')
    n1 = _contract(navbahor, 'SH-NS-02/2026', date(2026, 2, 10), date(2026, 8, 31), 7_000_000)
    _invoice(navbahor, n1, SIDE_DEBIT, 'EHF-NS-3', date(2026, 6, 1), 7_000_000, 0, date(2026, 6, 11))

    foyda = TaxType.objects.get(code='2')
    qqs = TaxType.objects.get(code='1')
    for tax, number, when, kind, assessed, paid in (
        (foyda, 'HS-001', date(2026, 10, 15), 'Soliq hisoboti', 6_000_000, 4_000_000),
        (foyda, 'HS-002', date(2026, 11, 15), 'Soliq hisoboti', 4_000_000, 3_000_000),
        (foyda, 'QT-003', date(2026, 12, 20), 'Qayta hisoblash', 2_000_000, 0),
        (qqs, 'HS-004', date(2026, 11, 15), 'Soliq hisoboti', 4_000_000, 4_800_000),
        (qqs, 'HS-005', date(2026, 12, 15), 'Soliq hisoboti', 3_000_000, 3_400_000),
    ):
        TaxDocument.objects.update_or_create(tax_type=tax, number=number, defaults={
            'date': when, 'kind': kind, 'assessed': D(assessed), 'paid_before': D(paid),
        })

    statement = BankStatement.objects.create(
        account='20208000486684884001', period_from=date(2026, 10, 1), period_to=date(2026, 12, 25),
        file_name='oborotka_demo.xlsx',
    )
    lines = [
        # Artel pays us (Kirim) — Debitor side.
        (date(2026, 12, 10), 'P-501', artel, 'SH-045/2026', 'EHF-148', 15_000_000, 0),
        (date(2026, 12, 12), 'P-502', artel, 'SH-045/2026', 'EHF-142', 10_000_000, 0),
        (date(2026, 12, 14), 'P-503', artel, 'SH-045/2026', 'EHF-150', 10_000_000, 0),
        (date(2026, 11, 20), 'P-410', artel, 'SH-078/2026', 'EHF-160', 30_000_000, 0),
        (date(2026, 12, 5), 'P-480', artel, 'SH-078/2026', 'EHF-161', 18_000_000, 0),
        (date(2026, 11, 28), 'P-455', artel, 'SH-091/2026', 'EHF-170', 20_000_000, 0),
        (date(2026, 12, 15), 'P-520', artel, 'SH-091/2026', 'EHF-171', 12_000_000, 0),
        (date(2025, 10, 20), 'P-090', artel, 'SH-039/2025', 'EHF-090', 20_000_000, 0),
        (date(2025, 2, 20), 'P-061', artel, 'SH-012/2025', 'EHF-061', 18_000_000, 0),
        (date(2026, 9, 20), 'P-330', baraka, 'SH-BT-03/2026', 'EHF-BT-7', 6_000_000, 0),
        (date(2026, 6, 20), 'P-210', navbahor, 'SH-NS-02/2026', 'EHF-NS-3', 7_000_000, 0),
        # We pay suppliers (Chiqim) — Kreditor side.
        (date(2026, 12, 8), 'P-470', artel, 'SH-102/2026', 'EHF-201', 0, 8_000_000),
        (date(2026, 12, 18), 'P-530', artel, 'SH-102/2026', 'EHF-206', 0, 4_000_000),
    ]
    for when, number, cp, contract, ehf, incoming, outgoing in lines:
        BankLine.objects.create(
            statement=statement, date=when, doc_number=number, counterparty_name=cp.name, stir=cp.stir,
            contract_number=contract, invoice_number=ehf, incoming=D(incoming), outgoing=D(outgoing),
            purpose='Shartnoma bo‘yicha to‘lov',
        )
