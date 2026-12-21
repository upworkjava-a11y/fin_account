"""Translate the Uzbek UI text that is still hard-coded in the HR templates.

Only whole text nodes (``>text<``) and the ``placeholder``, ``title`` and ``aria-label``
attributes are replaced, and only when the text matches a key in ``core.i18n_hr.HR_TEXT``
exactly. Anything not in the dictionary stays Uzbek, and so do the legal clause bodies
and data values (``value=`` attributes are never touched).
"""

import re

from django.utils.deprecation import MiddlewareMixin

from .i18n_hr import HR_TEXT
from .i18n_labels import resolve_lang

HR_PREFIX = '/app/hr/'
TEXT_NODE_RE = re.compile(r'>([^<>]+)<')
ATTR_RE = re.compile(r'\b(placeholder|title|aria-label|data-tip)="([^"]*)"')


REQUIRED_MESSAGE = 'Maydon bo‘sh qolishi mumkin emas.'
REQUIRED_SUFFIX = ': ' + REQUIRED_MESSAGE


def _translate_text(core, table):
    if core in table:
        return table[core]
    # "<field label>: Maydon bo‘sh qolishi mumkin emas." -> translate the label and the message
    if core.endswith(REQUIRED_SUFFIX) and REQUIRED_MESSAGE in table:
        label = core[: -len(REQUIRED_SUFFIX)]
        return f'{table.get(label, label)}: {table[REQUIRED_MESSAGE]}'
    return None


def _translate_node(match, table):
    raw = match.group(1)
    core = raw.strip()
    if not core:
        return match.group(0)
    translated = _translate_text(core, table)
    if translated is None:
        return match.group(0)
    return '>' + raw.replace(core, translated, 1) + '<'


class HrTextMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if not request.path.startswith(HR_PREFIX):
            return response
        if response.status_code != 200 or 'text/html' not in response.get('Content-Type', ''):
            return response
        table = HR_TEXT.get(resolve_lang(request))
        if not table:
            return response
        charset = response.charset or 'utf-8'
        html = response.content.decode(charset)
        html = TEXT_NODE_RE.sub(lambda m: _translate_node(m, table), html)
        html = ATTR_RE.sub(
            lambda m: f'{m.group(1)}="{table.get(m.group(2), m.group(2))}"', html
        )
        response.content = html.encode(charset)
        return response

