"""Local PDFs for a saved document or a bank payment order. Not a Didox original."""

import io
import zipfile
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

from hr.pdfgen import _register_fonts

from .labels import UZ


def _story_pdf(story, title):
    _register_fonts()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm, title=title)
    doc.build(story)
    return buf.getvalue()


def _p(text, size=10, bold=False):
    _register_fonts()
    style = ParagraphStyle(
        'ehf',
        fontName='FA-Bold' if bold else 'FA',
        fontSize=size,
        leading=size + 3,
    )
    return Paragraph(escape(str(text or '—')), style)


def document_pdf(document) -> bytes:
    e = UZ
    story = [
        _p(e['title'], 14, True),
        _p(e['local_id'] + ': ' + str(document.roaming_id), 8),
        Spacer(1, 4 * mm),
        _p(f"{e['col_kind']}: {e.get('kind_' + document.kind, document.kind)} ({e['dir_' + document.direction]})", 11, True),
        _p(f"{e['doc_no']}: {document.number}    {e['doc_date']}: {document.doc_date or ''}"),
        _p(f"{e['contract_no']}: {document.contract_number}    {e['contract_date']}: {document.contract_date or ''}"),
        Spacer(1, 3 * mm),
        _p(e['seller'], 11, True),
        _p(f"{document.seller_name}  STIR {document.seller_stir}"),
        _p(f"{document.seller_address}  {document.seller_bank}  MFO {document.seller_mfo}  {document.seller_account}"),
        Spacer(1, 2 * mm),
        _p(e['buyer'], 11, True),
        _p(f"{document.counterparty_name}  STIR {document.stir}  {document.phone}"),
        _p(document.buyer_address),
        Spacer(1, 3 * mm),
    ]
    data = [[
        e['line_name'], e['line_unit'], e['line_qty'], e['line_price'], e['line_vat'], e['line_gross'],
    ]]
    lines = list(document.lines.all())
    if lines:
        for line in lines:
            data.append([
                line.name, line.unit, str(line.qty), str(line.price), str(line.line_vat), str(line.line_gross),
            ])
    else:
        data.append(['—', '', '', '', str(document.vat_amount), str(document.amount_with_vat)])
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'FA-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'FA'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e6f4ff')),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#d0d7e2')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(table)
    story.append(Spacer(1, 3 * mm))
    story.append(_p(
        f"{e['col_net']}: {document.amount_wo_vat}   {e['col_vat']}: {document.vat_amount}   {e['col_gross']}: {document.amount_with_vat}",
        10, True,
    ))
    if document.transport_note:
        story.append(_p(document.transport_note, 9))
    if document.note:
        story.append(_p(document.note, 9))
    return _story_pdf(story, document.number or 'ehf')


def documents_download(documents):
    docs = list(documents)
    if len(docs) == 1:
        return document_pdf(docs[0]), f'{docs[0].number or docs[0].pk}.pdf', 'application/pdf'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as archive:
        for doc in docs:
            archive.writestr(f'{doc.number or doc.pk}.pdf', document_pdf(doc))
    return buf.getvalue(), 'ehf-hujjatlar.zip', 'application/zip'


def payment_order_pdf(org, amount) -> bytes:
    e = UZ
    story = [
        _p(e['bal_order'], 14, True),
        Spacer(1, 4 * mm),
        _p(f"{e['bal_receiver']}: {org['name']}"),
        _p(f"{e['bal_stir']}: {org['stir']}"),
        _p(f"{e['bal_oked']}: {org['oked']}"),
        _p(f"{e['bal_account']}: {org['account']}"),
        _p(f"{e['bal_bank_name']}: {org['bank']}"),
        _p(f"{e['bal_mfo']}: {org['mfo']}"),
        _p(f"{e['bal_sum']}: {amount or '—'} so‘m", 12, True),
        Spacer(1, 4 * mm),
        _p(e['local_id'], 8),
    ]
    return _story_pdf(story, 'tolov-topshiriqnomasi')
