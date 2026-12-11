"""TMZ Excel templates, import and export (local files only)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

from .models import Nomenclature, Receipt, Warehouse


NOM_HEADERS = [
    'Nomi', 'Turi', 'MXIK', 'O‘lchov', 'Schyot', 'QQS', 'Artikul', 'Shtrix-kod', 'Min qoldiq', 'Izoh', 'Faol',
]
RECEIPT_HEADERS = [
    'Kirim sanasi', 'Kirim turi', 'Kontragent', 'STIR', 'Hujjat raqami', 'Ombor kodi',
    'Mahsulot', 'Miqdor', 'Narx', 'QQS %',
]
BALANCE_HEADERS = [
    'Mahsulot', 'MXIK', 'Ombor', 'Boshlang‘ich', 'Kirim', 'Chiqim', 'Yakuniy', 'Jami tannarx',
]


def _book(headers, rows, title='TMZ'):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for row in rows:
        ws.append(list(row))
    for idx, _ in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = 16
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def nomenclature_template() -> bytes:
    sample = [['Metall profil', 'raw', '08417001001000000', 'kg', '1010', '12', 'MP-4040', '', '10', '40x40', '1']]
    return _book(NOM_HEADERS, sample, 'Nomenklatura')


def nomenclature_export(qs) -> bytes:
    rows = []
    for item in qs:
        rows.append([
            item.name, item.item_type, item.mxik, item.unit, item.gl_account,
            float(item.vat_rate), item.sku, item.barcode, float(item.min_qty),
            item.note, 1 if item.active else 0,
        ])
    return _book(NOM_HEADERS, rows, 'Nomenklatura')


def import_nomenclature(file_obj) -> tuple[int, list[str]]:
    wb = load_workbook(file_obj, data_only=True)
    ws = wb.active
    errors = []
    created = 0
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not row or not row[0]:
            continue
        name = str(row[0]).strip()
        item_type = str(row[1] or Nomenclature.TYPE_GOODS).strip().lower()
        if item_type not in dict(Nomenclature.TYPE_CHOICES):
            item_type = Nomenclature.TYPE_GOODS
        try:
            vat = Decimal(str(row[5] if row[5] is not None else '12'))
            min_qty = Decimal(str(row[8] if len(row) > 8 and row[8] is not None else '0'))
        except (InvalidOperation, TypeError):
            errors.append(f'Qator {i}: QQS/min qoldiq noto‘g‘ri')
            continue
        obj, was_new = Nomenclature.objects.update_or_create(
            name=name,
            defaults={
                'item_type': item_type,
                'mxik': str(row[2] or '').strip(),
                'unit': str(row[3] or 'dona').strip(),
                'gl_account': str(row[4] or '').strip(),
                'vat_rate': vat,
                'sku': str(row[6] or '').strip() if len(row) > 6 else '',
                'barcode': str(row[7] or '').strip() if len(row) > 7 else '',
                'min_qty': min_qty,
                'note': str(row[9] or '').strip() if len(row) > 9 else '',
                'active': str(row[10] if len(row) > 10 else '1') not in ('0', 'false', 'False', ''),
            },
        )
        if was_new:
            created += 1
    return created, errors


def receipt_template() -> bytes:
    sample = [['2026-12-01', 'ehf', 'Namuna MCHJ', '301112233', 'EHF-1', 'OMB-01', 'Metall profil', '10', '20000', '12']]
    return _book(RECEIPT_HEADERS, sample, 'Kirim')


def receipts_export(qs) -> bytes:
    rows = []
    for doc in qs.prefetch_related('lines__product', 'lines__warehouse'):
        lines = list(doc.lines.all())
        if not lines:
            rows.append([
                doc.receipt_date.isoformat(), doc.kind, doc.counterparty_name, doc.stir,
                doc.doc_number or doc.number, doc.warehouse.code if doc.warehouse_id else '',
                '', '', '', '',
            ])
            continue
        for line in lines:
            rows.append([
                doc.receipt_date.isoformat(), doc.kind, doc.counterparty_name, doc.stir,
                doc.doc_number or doc.number,
                (line.warehouse or doc.warehouse).code if (line.warehouse_id or doc.warehouse_id) else '',
                line.product.name, float(line.qty), float(line.price), float(line.vat_rate),
            ])
    return _book(RECEIPT_HEADERS, rows, 'Kirim')


def import_receipts(file_obj, *, activity=None) -> tuple[int, list[str]]:
    from datetime import date as date_cls

    from .services import money, next_number, qty

    wb = load_workbook(file_obj, data_only=True)
    ws = wb.active
    errors = []
    # group by (date, kind, party, stir, doc, wh)
    groups: dict[tuple, list] = {}
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not row or not row[0]:
            continue
        try:
            if hasattr(row[0], 'date'):
                rdate = row[0].date() if hasattr(row[0], 'date') else row[0]
            else:
                rdate = date_cls.fromisoformat(str(row[0])[:10])
        except ValueError:
            errors.append(f'Qator {i}: sana noto‘g‘ri')
            continue
        key = (rdate, str(row[1] or 'ehf'), str(row[2] or ''), str(row[3] or ''), str(row[4] or ''), str(row[5] or ''))
        groups.setdefault(key, []).append((i, row))

    created = 0
    for key, items in groups.items():
        rdate, kind, party, stir, doc_no, wh_code = key
        wh = Warehouse.objects.filter(code=wh_code).first() if wh_code else Warehouse.objects.filter(active=True).first()
        if not wh:
            errors.append(f'{doc_no or party}: ombor topilmadi')
            continue
        if kind not in dict(Receipt.KIND_CHOICES):
            kind = Receipt.KIND_OTHER
        receipt = Receipt.objects.create(
            number=next_number('KR', rdate.year),
            receipt_date=rdate,
            kind=kind,
            activity=activity,
            counterparty_name=party,
            stir=stir,
            doc_number=doc_no,
            warehouse=wh,
        )
        total_net = total_vat = total_gross = Decimal('0')
        for i, row in items:
            name = str(row[6] or '').strip()
            if not name:
                continue
            product = Nomenclature.objects.filter(name=name).first()
            if not product:
                product = Nomenclature.objects.create(name=name, unit='dona', item_type=Nomenclature.TYPE_GOODS)
            try:
                qv = qty(row[7] or 0)
                pv = money(row[8] or 0)
                vat_rate = Decimal(str(row[9] if row[9] is not None else '12'))
            except (InvalidOperation, TypeError):
                errors.append(f'Qator {i}: miqdor/narx')
                continue
            vat = money(qv * pv * vat_rate / Decimal('100'))
            tot = money(qv * pv + vat)
            ReceiptLine.objects.create(
                receipt=receipt, product=product, warehouse=wh,
                qty=qv, price=pv, vat_rate=vat_rate, vat_amount=vat, total=tot, unit_cost=pv,
            )
            total_net += money(qv * pv)
            total_vat += vat
            total_gross += tot
        receipt.total_net = total_net
        receipt.total_vat = total_vat
        receipt.total_gross = total_gross
        receipt.save()
        created += 1
    return created, errors


def balances_export(rows) -> bytes:
    out = []
    for r in rows:
        out.append([
            r['product'].name, r['product'].mxik, r['warehouse'].name,
            float(r['open']), float(r['qin']), float(r['qout']), float(r['close']), float(r['cost']),
        ])
    return _book(BALANCE_HEADERS, out, 'Qoldiqlar')


def issues_export(qs) -> bytes:
    headers = ['Sana', 'Raqam', 'Turi', 'Kontragent', 'Ombor', 'Mahsulot', 'Miqdor', 'Summa', 'Holat']
    rows = []
    for doc in qs.prefetch_related('lines__product'):
        line = doc.lines.first()
        rows.append([
            doc.issued_at.strftime('%Y-%m-%d %H:%M'),
            doc.number, doc.kind, doc.counterparty_name, doc.warehouse.name,
            line.product.name if line else '',
            float(line.qty) if line else 0,
            float(doc.total_sale or doc.total_cost),
            doc.status,
        ])
    return _book(headers, rows, 'Chiqim')
