import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from hr.pdfgen import _register_fonts


def act_pdf(title: str, lines: list[str]) -> bytes:
    _register_fonts()
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    pdf.setTitle(title)
    pdf.setFont('FA', 14)
    pdf.drawString(40, 800, title)
    pdf.setFont('FA', 10)
    y = 770
    for line in lines:
        pdf.drawString(40, y, str(line)[:110])
        y -= 16
        if y < 40:
            pdf.showPage()
            pdf.setFont('FA', 10)
            y = 800
    pdf.save()
    return buf.getvalue()
