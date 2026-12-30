"""Excel templates, imports, and exports for Solishtirma dalolatnoma."""

from datetime import date, datetime
from io import BytesIO

from openpyxl import Workbook, load_workbook

TAX_HEADERS = [
    'Qoldiq sanasi', 'Qarzdorlik turi', 'Hujjat sanasi', 'Hujjat raqami', 'Hujjat turi',
    'Soliq nomi', 'Soliq kodi', 'Qoldiq',
]
PARTY_HEADERS = [
    'Qoldiq sanasi', 'Qarzdorlik turi', 'Korxona nomi', 'STIR', 'Rahbar F.I.Sh.', 'Telefon',
    'Kontragent turi', 'Bank hisob raqami', 'MFO', 'Shartnoma raqami', 'Boshlanish sanasi',
    'Tugash sanasi', 'Shartnoma summasi', 'EHF raqami', 'EHF sanasi', 'EHF summasi',
    'Jami to‘langan', 'Qoldiq to‘lov',
]
BANK_HEADERS = [
    'Sana', 'Hujjat raqami', 'Kontragent nomi', 'STIR', 'Shartnoma raqami', 'EHF raqami',
    'Kirim', 'Chiqim', 'To‘lov maqsadi', 'Soliq kodi',
]
DIRECTORY_HEADERS = [
    'Korxona nomi', 'STIR', 'Rahbar F.I.Sh.', 'Rezidentlik', 'Davlat', 'TIN', 'Telefon',
    'Kontragent turi', 'Bank hisob raqami', 'MFO', 'Shartnoma raqami', 'Shartnoma sanasi',
    'Tugash sanasi', 'Shartnoma turi', 'Summasi', 'Valyuta',
]


def workbook_bytes(title, headers, rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for row in rows:
        ws.append([_cell(v) for v in row])
    for idx, header in enumerate(headers, start=1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = max(12, min(40, len(str(header)) + 4))
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _cell(value):
    if isinstance(value, (date, datetime)):
        return value
    return value


def read_rows(uploaded):
    wb = load_workbook(uploaded, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], []
    headers = [str(h or '').strip() for h in rows[0]]
    out = []
    for raw in rows[1:]:
        if not raw or all(v in (None, '') for v in raw):
            continue
        out.append({headers[i]: raw[i] for i in range(min(len(headers), len(raw)))})
    return headers, out


def parse_date(value):
    if value in (None, ''):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ('%d.%m.%Y', '%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def text(value):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()
