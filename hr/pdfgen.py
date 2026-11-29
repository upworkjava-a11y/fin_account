"""PDF rendering for generated HR documents (contracts and orders) with optional QR code."""

from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

_FONTS_READY = False


def _font_candidates(name):
    base = Path(settings.BASE_DIR)
    return [
        base / 'static' / 'fonts' / name,
        Path('/usr/share/fonts/truetype/dejavu') / name,
        Path('C:/Windows/Fonts') / ('arialbd.ttf' if 'Bold' in name else 'arial.ttf'),
    ]


def _register_fonts():
    global _FONTS_READY
    if _FONTS_READY:
        return
    for alias, name in (('FA', 'DejaVuSans.ttf'), ('FA-Bold', 'DejaVuSans-Bold.ttf')):
        for path in _font_candidates(name):
            if path.exists():
                pdfmetrics.registerFont(TTFont(alias, str(path)))
                break
        else:
            raise RuntimeError(f'Font {name} not found; place it in static/fonts/.')
    _FONTS_READY = True


class _QR(Flowable):
    def __init__(self, value, size=28 * mm):
        super().__init__()
        self.value = value
        self.size = size
        self.width = size
        self.height = size

    def draw(self):
        widget = QrCodeWidget(self.value)
        x1, y1, x2, y2 = widget.getBounds()
        w, h = x2 - x1, y2 - y1
        drawing = Drawing(self.size, self.size, transform=[self.size / w, 0, 0, self.size / h, 0, 0])
        drawing.add(widget)
        renderPDF.draw(drawing, self.canv, 0, 0)


def render_pdf(title: str, blocks: list[dict], *, qr_url: str | None = None, footer: str = '') -> bytes:
    _register_fonts()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title=title,
        author='FinAccount.uz',
    )
    base = ParagraphStyle('base', fontName='FA', fontSize=9.5, leading=13.5, alignment=TA_JUSTIFY, spaceAfter=3)
    s_title = ParagraphStyle('title', parent=base, fontName='FA-Bold', fontSize=13, leading=17, alignment=TA_CENTER, spaceAfter=8)
    s_h = ParagraphStyle('h', parent=base, fontName='FA-Bold', fontSize=10.5, spaceBefore=8, spaceAfter=3, alignment=0)
    s_li = ParagraphStyle('li', parent=base, leftIndent=10 * mm)
    s_cell = ParagraphStyle('cell', parent=base, fontSize=8.8, leading=12, alignment=0)
    s_cell_b = ParagraphStyle('cellb', parent=s_cell, fontName='FA-Bold')
    s_meta_r = ParagraphStyle('metar', parent=base, alignment=2)
    s_meta_l = ParagraphStyle('metal', parent=base, alignment=0)

    story = []
    for b in blocks:
        kind = b.get('t')
        if kind == 'title':
            story.append(Paragraph(escape(b['x']), s_title))
        elif kind == 'meta':
            t = Table(
                [[Paragraph(escape(b.get('l', '')), s_meta_l), Paragraph(escape(b.get('r', '')), s_meta_r)]],
                colWidths=[85 * mm, 85 * mm],
            )
            t.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0)]))
            story += [t, Spacer(1, 4)]
        elif kind == 'h':
            story.append(Paragraph(escape(b['x']), s_h))
        elif kind == 'p':
            story.append(Paragraph(escape(b['x']), base))
        elif kind == 'li':
            story.append(Paragraph(escape(b['x']), s_li))
        elif kind == 'sign':
            story.append(Spacer(1, 10))
            story.append(Paragraph(escape(b['x']), s_h))
        elif kind == 'req':
            rows = max(len(b['ee']), len(b['er']))
            data = [[Paragraph('Ходим маълумотлари', s_cell_b), Paragraph('Иш берувчининг маълумотлари', s_cell_b)]]
            for i in range(rows):
                left = b['ee'][i] if i < len(b['ee']) else ('', '')
                right = b['er'][i] if i < len(b['er']) else ('', '')
                data.append([
                    Paragraph(f'<b>{escape(left[0])}</b> {escape(left[1] or "")}', s_cell) if left[0] else '',
                    Paragraph(f'<b>{escape(right[0])}</b> {escape(right[1] or "")}', s_cell) if right[0] else '',
                ])
            t = Table(data, colWidths=[85 * mm, 85 * mm])
            t.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#9aa7b8')),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eef3fb')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            story += [t, Spacer(1, 22)]
            sign = Table(
                [[Paragraph('Ходим имзоси: ____________________', s_cell),
                  Paragraph('Иш берувчи имзоси: ____________________', s_cell)]],
                colWidths=[85 * mm, 85 * mm],
            )
            story.append(sign)

    if qr_url:
        qr_table = Table(
            [[_QR(qr_url), Paragraph('Hujjat haqiqiyligini QR-kod orqali tekshiring.<br/>' + escape(qr_url), s_cell)]],
            colWidths=[32 * mm, 138 * mm],
        )
        qr_table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
        story.append(Spacer(1, 12))
        story.append(KeepTogether([qr_table]))

    def _footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont('FA', 7.5)
        canvas.setFillColor(colors.HexColor('#6b7a90'))
        canvas.drawString(20 * mm, 10 * mm, footer or 'FinAccount.uz')
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f'{_doc.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
