import json

from django import template
from django.utils.safestring import mark_safe

from assets.calc import money, som

register = template.Library()


@register.filter
def tojson(value):
    return mark_safe(json.dumps(value, ensure_ascii=False).replace('<', '\\u003c'))


@register.filter
def somf(value):
    if value in (None, ''):
        return '—'
    return som(value)


@register.filter
def split_csv(value):
    return [part.strip() for part in str(value).split(',') if part.strip()]


@register.filter
def trim0(value):
    text = str(value)
    return text.rstrip('0').rstrip('.') if '.' in text else text


@register.filter
def plain(value):
    if value in (None, ''):
        return '0'
    return format(money(value), 'f')
