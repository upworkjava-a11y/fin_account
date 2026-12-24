from io import BytesIO

from openpyxl import Workbook, load_workbook

from .calc import money
from .models import FixedAsset
from .services import commission, refresh_cost


def workbook_bytes(title, headers, rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for row in rows:
        ws.append(list(row))
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def registry_template() -> bytes:
    return workbook_bytes('Reestr', [
        'Inventar raqami', 'Nomi', 'MXIK', 'Turi', 'Boshlangich', 'Yillik norma',
        'Bolim', 'MOL', 'Holati',
    ], [])


def import_registry(uploaded) -> int:
    wb = load_workbook(uploaded, data_only=True)
    ws = wb.active
    created = 0
    rows = list(ws.iter_rows(values_only=True))
    for raw in rows[1:]:
        if not raw or not raw[0]:
            continue
        inv = str(raw[0]).strip()
        if FixedAsset.objects.filter(inv_number=inv).exists():
            continue
        name = str(raw[1] or '').strip() or inv
        cost = money(raw[4] if len(raw) > 4 else 0)
        rate = money(raw[5] if len(raw) > 5 else 0)
        asset = FixedAsset.objects.create(
            inv_number=inv,
            name=name,
            mxik=str(raw[2] or ''),
            asset_type=str(raw[3] or 'Boshqa asosiy vositalar'),
            purchase_net=cost,
            purchase_cost=cost,
            gross_value=cost,
            residual=cost,
            annual_rate=rate,
            department=str(raw[6] or '') if len(raw) > 6 else '',
            mol_name=str(raw[7] or '') if len(raw) > 7 else '',
            status=FixedAsset.STATUS_WAREHOUSE,
        )
        refresh_cost(asset)
        status = str(raw[8] or '') if len(raw) > 8 else ''
        if status.lower() in ('faol', 'active') and rate:
            commission(asset, asset.department, asset.mol_name, None, rate, '9420')
        created += 1
    return created


def count_template() -> bytes:
    return workbook_bytes('Inventar', [
        'Inventar raqami', 'Nomi', 'MXIK', 'Bolim', 'Haqiqatda miqdor', 'Haqiqatda summa', 'Holati',
    ], [])
