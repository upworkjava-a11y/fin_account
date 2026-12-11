"""Extract ordered text + image references from the TMZ docx."""
from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
DOC = ROOT / 'unzipped' / 'word' / 'document.xml'
RELS = ROOT / 'unzipped' / 'word' / '_rels' / 'document.xml.rels'
OUT = ROOT / 'extracted.md'
MEDIA = ROOT / 'images'

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
REL_NS = '{http://schemas.openxmlformats.org/package/2006/relationships}'

MEDIA.mkdir(parents=True, exist_ok=True)
src_media = ROOT / 'unzipped' / 'word' / 'media'
for f in src_media.iterdir():
    (MEDIA / f.name).write_bytes(f.read_bytes())

rels = {}
for rel in ET.parse(RELS).getroot():
    rid = rel.attrib.get('Id')
    target = rel.attrib.get('Target')
    if rid and target:
        rels[rid] = target

lines: list[str] = []
img_n = 0
body = ET.parse(DOC).getroot().find(f'{W}body')
assert body is not None

for el in body:
    tag = el.tag
    if tag == f'{W}p':
        texts = []
        for t in el.iter(f'{W}t'):
            if t.text:
                texts.append(t.text)
        text = ''.join(texts).strip()
        # drawings / images
        imgs = []
        for blip in el.iter(f'{A}blip'):
            rid = blip.attrib.get(f'{R}embed') or blip.attrib.get(f'{R}link')
            if rid and rid in rels:
                imgs.append(rels[rid])
        if text:
            # heading heuristic: short ALLCAPS-ish or numbered sections
            lines.append(text)
        for target in imgs:
            img_n += 1
            name = Path(target).name
            lines.append(f'\n![IMAGE {img_n}: {name}](images/{name})\n')
            lines.append(f'<!-- image file: {name} rid image#{img_n} -->\n')
    elif tag == f'{W}tbl':
        lines.append('\n### TABLE\n')
        for row in el.iter(f'{W}tr'):
            cells = []
            for cell in row.findall(f'{W}tc'):
                cell_text = []
                for t in cell.iter(f'{W}t'):
                    if t.text:
                        cell_text.append(t.text)
                cells.append(''.join(cell_text).strip())
            lines.append('| ' + ' | '.join(cells) + ' |')
        lines.append('')

OUT.write_text('\n'.join(lines), encoding='utf-8')
print(f'wrote {OUT} ({len(lines)} lines, {img_n} images)')
print(f'copied media -> {MEDIA}')
