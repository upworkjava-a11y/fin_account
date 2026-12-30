"""Akt sverka PDF."""

import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from hr.pdfgen import _register_fonts

from .services import som


def akt_sverka_pdf(ctx) -> bytes:
    _register_fonts()
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    pdf.setTitle('Solishtirma dalolatnoma')
    width, height = A4
    y = height - 50
    pdf.setFont('FA', 14)
    pdf.drawCentredString(width / 2, y, 'SOLISHTIRMA DALOLATNOMA (AKT SVERKA)')
    y -= 20
    pdf.setFont('FA', 10)
    pdf.drawCentredString(width / 2, y, f"{ctx['date'].strftime('%d.%m.%Y')} holatiga")
    y -= 28
    for line in ctx['parties']:
        pdf.drawString(40, y, line[:110])
        y -= 15
    y -= 10
    headers = [('Sana', 40), ('Hujjat', 110), ('Debet', 330), ('Kredit', 430)]
    pdf.setFont('FA', 10)
    for label, x in headers:
        pdf.drawString(x, y, label)
    y -= 6
    pdf.line(40, y, width - 40, y)
    y -= 14
    for when, doc, debit, credit in ctx['ops']:
        if y < 90:
            pdf.showPage()
            pdf.setFont('FA', 10)
            y = height - 50
        pdf.drawString(40, y, when.strftime('%d.%m.%Y'))
        pdf.drawString(110, y, str(doc)[:36])
        pdf.drawRightString(400, y, som(debit) if debit else '')
        pdf.drawRightString(500, y, som(credit) if credit else '')
        y -= 14
    y -= 4
    pdf.line(40, y, width - 40, y)
    y -= 16
    pdf.drawString(110, y, 'Jami')
    pdf.drawRightString(400, y, som(ctx['debit_total']))
    pdf.drawRightString(500, y, som(ctx['credit_total']))
    y -= 24
    for line in ctx['conclusion']:
        pdf.drawString(40, y, line[:110])
        y -= 15
    y -= 30
    pdf.drawString(40, y, 'Rahbar ______________')
    pdf.drawString(320, y, 'Rahbar ______________')
    y -= 20
    pdf.drawString(40, y, 'Bosh hisobchi ______________')
    pdf.drawString(320, y, 'Bosh hisobchi ______________')
    pdf.save()
    return buf.getvalue()
