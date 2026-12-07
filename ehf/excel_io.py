"""Excel templates and import for bulk local documents. Nothing is sent to Didox."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO

from django.core.files.base import ContentFile
from openpyxl import Workbook, load_workbook

from .models import Counterparty, Document, DocumentLine, ExcelUpload
from .seed import org_profile

BASE_HEADERS = [
    'Hujjat raqami',
    'Hujjat sanasi',
    'Shartnoma raqami',
    'Shartnoma sanasi',
    'Kontragent nomi',
    'STIR',
    'Telefon',
    'Tovar yoki xizmat',
    'O‘lchov',
    'Miqdor',
    'Narx',
    'QQS stavkasi',
]

CARDS = [
    {
        'key': 'fast',
        'icon': 'doc',
        'label_key': 'card_invoice',
        'kind': Document.KIND_INVOICE,
        'accept': '.xlsx',
        'pdf': False,
        'extra': [],
    },
    {
        'key': 'invoice',
        'icon': 'docs',
        'label_key': 'card_invoice_full',
        'kind': Document.KIND_INVOICE,
        'accept': '.xlsx',
        'pdf': False,
        'extra': [],
    },
    {
        'key': 'ttn',
        'icon': 'truck',
        'label_key': 'card_ttn',
        'kind': Document.KIND_TTN,
        'accept': '.xlsx',
        'pdf': False,
        'extra': ['Transport eslatmasi'],
    },
    {
        'key': 'hybrid',
        'icon': 'hybrid',
        'label_key': 'card_hybrid',
        'kind': Document.KIND_HYBRID,
        'accept': '.xlsx',
        'pdf': False,
        'extra': [],
    },
    {
        'key': 'free',
        'icon': 'pages',
        'label_key': 'card_free',
        'kind': Document.KIND_FREE,
        'accept': '.xlsx,.pdf',
        'pdf': True,
        'extra': ['Izoh'],
    },
]


def card_by_key(key):
    for card in CARDS:
        if card['key'] == key:
            return card
    return None


def headers_for(card):
    return BASE_HEADERS + card['extra']


def build_template(card) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = 'Hujjatlar'
    sheet.append(headers_for(card))
    sheet.column_dimensions['A'].width = 18
    buf = BytesIO()
    book.save(buf)
    return buf.getvalue()


def guide_text(card) -> str:
    cols = ', '.join(headers_for(card))
    return (
        f"{card['key']} — yo‘riqnoma\n\n"
        "Har bir qator bitta hujjat bo‘ladi. Birinchi qator — ustun nomlari, uni o‘zgartirmang.\n"
        f"Ustunlar: {cols}.\n"
        "Sana formati: kk.oo.yyyy yoki yyyy-oo-kk.\n"
        "Raqam, kontragent nomi yoki STIR bo‘sh qolsa, hujjat Qoralamada qoladi.\n"
        "To‘liq qator Chiquvchi ro‘yxatga mahalliy hujjat sifatida yoziladi. Didox ga yuborilmaydi.\n"
        "Erkin shakl kartasida PDF alohida biriktiriladi; Excel qatorlari baribir hujjat yaratadi.\n"
    )


def _parse_date(value):
    if value is None or value == '':
        return None
    if hasattr(value, 'date'):
        return value.date()
    if hasattr(value, 'year') and hasattr(value, 'month'):
        return value
    text = str(value).strip()
    for fmt in ('%d.%m.%Y', '%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _decimal(value, default='0'):
    if value is None or value == '':
        return Decimal(default)
    try:
        return Decimal(str(value).replace(' ', '').replace(',', '.'))
    except (InvalidOperation, ValueError):
        raise ValueError(str(value))


def import_workbook(upload_file, card):
    """Create local documents from an xlsx. Returns (created, skipped, notes)."""
    name = getattr(upload_file, 'name', 'upload.xlsx')
    if not name.lower().endswith('.xlsx'):
        raise ValueError('xlsx')
    raw = upload_file.read()
    book = load_workbook(BytesIO(raw), data_only=True)
    sheet = book.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError('empty')
    expected = headers_for(card)
    header = [str(c).strip() if c is not None else '' for c in rows[0]]
    if header[:len(expected)] != expected:
        raise ValueError('header')

    org = org_profile()
    created = 0
    skipped = 0
    notes = []
    for offset, row in enumerate(rows[1:], start=2):
        if not row or all(cell is None or str(cell).strip() == '' for cell in row):
            continue
        data = {expected[i]: row[i] if i < len(row) else None for i in range(len(expected))}
        try:
            doc_date = _parse_date(data['Hujjat sanasi'])
            contract_date = _parse_date(data['Shartnoma sanasi'])
            qty = _decimal(data['Miqdor'])
            price = _decimal(data['Narx'])
            rate = _decimal(data['QQS stavkasi'], '12')
        except ValueError as exc:
            skipped += 1
            notes.append(f'{offset}: {exc}')
            continue
        number = str(data['Hujjat raqami'] or '').strip()
        party_name = str(data['Kontragent nomi'] or '').strip()
        stir = str(data['STIR'] or '').strip()
        incomplete = not (number and party_name and stir)
        party = None
        if stir:
            party, _ = Counterparty.objects.get_or_create(
                stir=stir[:14],
                defaults={'name': party_name or stir, 'phone': str(data['Telefon'] or '')[:32]},
            )
        doc = Document.objects.create(
            direction=Document.DIR_OUT,
            kind=card['kind'],
            status=Document.ST_DRAFT if incomplete else Document.ST_WAIT_PARTNER,
            is_draft=incomplete,
            risk=Document.RISK_UNKNOWN if incomplete else Document.RISK_LOW,
            number=number,
            doc_date=doc_date,
            contract_number=str(data['Shartnoma raqami'] or '')[:64],
            contract_date=contract_date,
            counterparty=party,
            counterparty_name=party_name,
            stir=stir[:14],
            phone=str(data['Telefon'] or '')[:32],
            seller_name=org['name'],
            seller_stir=org['stir'],
            seller_address=org['address'],
            seller_bank=org['bank'],
            seller_mfo=org['mfo'],
            seller_account=org['account'],
            transport_note=str(data.get('Transport eslatmasi') or '')[:2000],
            note=str(data.get('Izoh') or '')[:2000],
        )
        item = str(data['Tovar yoki xizmat'] or '').strip()
        if item or qty or price:
            DocumentLine.objects.create(
                document=doc, position=1, name=item, unit=str(data['O‘lchov'] or '')[:32],
                qty=qty, price=price, vat_rate=rate,
            )
            doc.recalculate()
            doc.save(update_fields=['amount_wo_vat', 'vat_amount', 'amount_with_vat'])
        created += 1

    upload = ExcelUpload(
        kind=card['key'],
        original_name=name,
        created_count=created,
        skipped_count=skipped,
        message='; '.join(notes)[:500],
    )
    upload.file.save(name, ContentFile(raw), save=True)
    return upload
