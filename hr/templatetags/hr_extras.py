"""Formatting helpers for the payroll screens."""

from __future__ import annotations

from decimal import Decimal

from django import template

from ..payroll_calc import num, parse_date

register = template.Library()


@register.filter
def mny(value, places: int = 2):
    """1365000 -> '1 365 000', 57509.88 -> '57 509,88'. Empty/None -> '0'."""
    d = num(value)
    neg = d < 0
    d = abs(d).quantize(Decimal('0.01'))
    whole, frac = f'{d:.2f}'.split('.')
    whole = f'{int(whole):,}'.replace(',', '\u00a0')
    out = whole if frac == '00' else f'{whole},{frac}'
    return ('-' if neg else '') + out


@register.filter
def mny2(value):
    """Always two decimals: 103517.78 -> '103 517,78', 0 -> '0,00'."""
    d = num(value).quantize(Decimal('0.01'))
    neg = d < 0
    whole, frac = f'{abs(d):.2f}'.split('.')
    return ('-' if neg else '') + f'{int(whole):,}'.replace(',', '\u00a0') + ',' + frac


@register.filter
def qty(value):
    """Days / quantities: 22 -> '22', 2.5 -> '2,5'."""
    d = num(value)
    if d == d.to_integral_value():
        return str(int(d))
    return f'{d.normalize():f}'.replace('.', ',')


@register.filter
def pct(value):
    """12.00 -> '12', 0.10 -> '0,1'."""
    return qty(value)


@register.filter
def iso(value):
    d = parse_date(value)
    return d.isoformat() if d else ''


@register.filter
def dmy(value):
    d = parse_date(value)
    return d.strftime('%d.%m.%Y') if d else ''


@register.filter
def get(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def rng(n):
    return range(int(n or 0))


@register.filter
def lead(text):
    """'9-Mehnat ta'tiliga…' -> '9'."""
    return str(text or '').split('-', 1)[0]


@register.filter
def short(text):
    """Drop the 'N-' prefix of reference labels."""
    parts = str(text or '').split('-', 1)
    return parts[1] if len(parts) == 2 and parts[0].isdigit() else text


# ---- manual-input widgets (render plain values when the month is locked) --------------------------

from django.utils.html import format_html  # noqa: E402


@register.filter
def inp(value):
    """Number for an <input>: 1365000.00 -> '1365000', 57509.88 -> '57509,88', 0/None/'' -> ''."""
    if value is None or str(value).strip() == '':
        return ''
    d = num(value)
    if d == 0:
        return ''
    text = format(d.normalize(), 'f')
    return text.replace('.', ',')


@register.simple_tag(takes_context=True)
def minput(context, name, value='', cls='', kind='text', placeholder='', maxlength=''):
    """A manual input cell. Locked month -> plain text (no <input> in the DOM)."""
    value = '' if value is None else value
    if context.get('locked'):
        return format_html('<span class="locked-val">{}</span>', value if value != '' else '—')
    extra = format_html(' placeholder="{}"', placeholder) if placeholder else ''
    if maxlength:
        extra += format_html(' maxlength="{}"', maxlength)
    return format_html(
        '<input class="cell-manual {}" type="{}" name="{}" value="{}"{}>', cls, kind, name, value, extra
    )


@register.simple_tag(takes_context=True)
def mselect(context, name, value, options, cls='', blank=True, blank_label=''):
    """A manual <select>. ``options`` = list of strings or (value, label) pairs. Locked -> plain text."""
    pairs = [(o, o) if not isinstance(o, (list, tuple)) else (o[0], o[1]) for o in options]
    value = '' if value is None else str(value)
    if context.get('locked'):
        label = next((lab for val, lab in pairs if str(val) == value), '')
        return format_html('<span class="locked-val">{}</span>', label or '—')
    opts = []
    if blank:
        opts.append(format_html('<option value="">{}</option>', blank_label or '—'))
    for val, lab in pairs:
        sel = ' selected' if str(val) == value else ''
        opts.append(format_html('<option value="{}"{}>{}</option>', val, sel, lab))
    from django.utils.safestring import mark_safe
    return format_html('<select class="cell-manual {}" name="{}">{}</select>', cls, name, mark_safe(''.join(opts)))


@register.simple_tag
def tip(text, level=''):
    """The small (i) tooltip: {% tip "Matn" %} or {% tip "Matn" "warn" %}."""
    return format_html('<i class="info-tip {}" tabindex="0" data-tip="{}">i</i>', level, text)


@register.simple_tag
def ename(emp_id, key, group='', i=''):
    """Input name per hr/payroll_forms.py: e<emp>__<key>  or  e<emp>__<group>__<i>__<field>."""
    if group != '':
        return f'e{emp_id}__{group}__{i}__{key}'
    return f'e{emp_id}__{key}'
