"""TMZ PDF acts and waybills (ReportLab)."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from hr.pdfgen import _register_fonts


def _story_pdf(story, title: str) -> bytes:
    _register_fonts()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
        title=title,
    )
    doc.build(story)
    return buf.getvalue()


def _p(text, size=10, bold=False):
    _register_fonts()
    style = ParagraphStyle(
        'tmz',
        fontName='FA-Bold' if bold else 'FA',
        fontSize=size,
        leading=size + 3,
    )
    return Paragraph(escape(str(text or '—')), style)


def _table(data):
    table = Table(data, repeatRows=1, hAlign='LEFT')
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'FA-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'FA'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef8')),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#d0d7e2')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return table


def transfer_waybill(transfer) -> bytes:
    story = [
        _p('Ichki ko‘chirish yuk xati', 14, True),
        _p(f'Hujjat: {transfer.number}    Sana: {transfer.transferred_at:%d.%m.%Y %H:%M}'),
        _p(f'Qaysi ombordan: {transfer.source.name} ({transfer.source.code})'),
        _p(f'Qaysi omborga: {transfer.destination.name} ({transfer.destination.code})'),
        _p(f'Topshirdi: {transfer.handed_by or "—"}    Qabul qildi: {transfer.received_by or "—"}'),
        _p(f'Izoh: {transfer.note or "—"}'),
        Spacer(1, 4 * mm),
    ]
    data = [['№', 'Mahsulot', 'MXIK', 'O‘lchov', 'Miqdor', 'Birlik tannarx', 'Jami']]
    for i, line in enumerate(transfer.lines.select_related('product'), start=1):
        data.append([
            str(i), line.product.name, line.product.mxik, line.product.unit,
            str(line.qty), str(line.unit_cost), str(line.total),
        ])
    story.append(_table(data))
    story.append(Spacer(1, 4 * mm))
    story.append(_p(f'Jami ko‘chirilayotgan summa (tannarx): {transfer.total_cost} so‘m', 11, True))
    story.append(Spacer(1, 10 * mm))
    story.append(_p('Topshirdi: ______________          Qabul qildi: ______________'))
    return _story_pdf(story, transfer.number or 'transfer')


def issue_act(issue) -> bytes:
    titles = {
        'sale': 'Sotuv / EHF asosida chiqim',
        'writeoff': 'Hisobdan chiqarish dalolatnomasi',
        'production': 'Ishlab chiqarishga chiqim',
        'return': 'Qaytarish akti (vozvrat)',
        'shortage': 'Kamomadni hisobdan chiqarish dalolatnomasi',
    }
    title = titles.get(issue.kind, 'Chiqim dalolatnomasi')
    story = [
        _p(title, 14, True),
        _p(f'Hujjat: {issue.number}    Sana: {issue.issued_at:%d.%m.%Y %H:%M}'),
        _p(f'Ombor: {issue.warehouse.name}'),
        _p(f'Kontragent: {issue.counterparty_name or "—"}  STIR: {issue.stir or "—"}'),
    ]
    if issue.kind == 'sale' and issue.power_of_attorney:
        story.append(_p(
            f'Ishonchnoma: {issue.poa_number} / {issue.poa_date} / {issue.poa_name} / {issue.poa_pinfl}',
            9,
        ))
    if issue.writeoff_reason:
        story.append(_p(f'Sabab: {issue.writeoff_reason}'))
    if issue.return_reason:
        story.append(_p(f'Qaytarish sababi: {issue.return_reason}'))
    if issue.shortage_reason:
        story.append(_p(f'Kamomad sababi: {issue.shortage_reason}'))
    if issue.note:
        story.append(_p(f'Izoh: {issue.note}'))
    story.append(Spacer(1, 4 * mm))

    if issue.kind == 'sale':
        data = [['№', 'Mahsulot', 'Miqdor', 'Tannarx', 'Ustama %', 'Sotuv', 'QQS', 'Jami']]
        for i, line in enumerate(issue.lines.select_related('product'), start=1):
            data.append([
                str(i), line.product.name, str(line.qty), str(line.unit_cost),
                str(line.markup_pct), str(line.sale_price), str(line.vat_amount), str(line.total),
            ])
    else:
        data = [['№', 'Mahsulot', 'Miqdor', 'Birlik tannarx', 'Jami tannarx']]
        for i, line in enumerate(issue.lines.select_related('product'), start=1):
            data.append([
                str(i), line.product.name, str(line.qty), str(line.unit_cost),
                str((line.qty * line.unit_cost).quantize(line.unit_cost)),
            ])
    story.append(_table(data))
    story.append(Spacer(1, 4 * mm))
    if issue.kind == 'sale':
        story.append(_p(
            f'Tannarx: {issue.total_cost}   QQS: {issue.total_vat}   '
            f'To‘lovga: {issue.total_sale}   Yalpi foyda: {issue.total_profit}',
            10, True,
        ))
    else:
        story.append(_p(f'Jami tannarx: {issue.total_cost} so‘m', 11, True))
    if issue.kind == 'shortage' and issue.guilty_status == 'found':
        story.append(Spacer(1, 3 * mm))
        story.append(_p('Aybdor xodimlar', 11, True))
        gdata = [['Xodim', 'Undirish usuli', 'Summa', 'Ulush %']]
        for g in issue.guilty_parties.all():
            gdata.append([g.employee_name or str(g.employee_id), g.recover_method, str(g.amount), str(g.share_pct)])
        if len(gdata) > 1:
            story.append(_table(gdata))
    story.append(Spacer(1, 10 * mm))
    story.append(_p('Imzo: ______________          Bosh buxgalter: ______________'))
    return _story_pdf(story, issue.number or 'issue')


def stocktake_act(stocktake) -> bytes:
    story = [
        _p('Solishtirma dalolatnoma (inventarizatsiya)', 14, True),
        _p(f'Hujjat: {stocktake.number}    Sana: {stocktake.taken_at:%d.%m.%Y %H:%M}'),
        _p(f'Ombor: {stocktake.warehouse.name}'),
        _p(f'Asos: {stocktake.basis or "—"}'),
        _p(f'Komissiya raisi: {stocktake.chair or "—"}'),
        _p(f'A’zolar: {stocktake.members or "—"}'),
        Spacer(1, 4 * mm),
    ]
    data = [['№', 'Mahsulot', 'Hisobdagi', 'Haqiqiy', 'Farq', 'Kamomad', 'Ortiqcha', 'Izoh']]
    for i, line in enumerate(stocktake.lines.select_related('product'), start=1):
        diff = line.actual_qty - line.book_qty
        data.append([
            str(i), line.product.name, str(line.book_qty), str(line.actual_qty), str(diff),
            str(line.shortage_amount), str(line.surplus_amount), line.comment or '',
        ])
    story.append(_table(data))
    story.append(Spacer(1, 4 * mm))
    story.append(_p(
        f'Hisobdagi: {stocktake.book_total}   Haqiqiy: {stocktake.actual_total}   '
        f'Ortiqcha: +{stocktake.surplus_total}   Kamomad: −{stocktake.shortage_total}',
        10, True,
    ))
    story.append(Spacer(1, 10 * mm))
    story.append(_p('Komissiya imzolari: ______________  ______________  ______________'))
    return _story_pdf(story, stocktake.number or 'stocktake')
