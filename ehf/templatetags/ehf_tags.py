from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def money(value):
    try:
        amount = Decimal(str(value or 0)).quantize(Decimal('0.01'))
    except Exception:
        return value
    sign = '-' if amount < 0 else ''
    whole, frac = f'{abs(amount):.2f}'.split('.')
    groups = []
    while whole:
        groups.append(whole[-3:])
        whole = whole[:-3]
    return sign + ' '.join(reversed(groups)) + ',' + frac


@register.filter
def ehf_label(mapping, key):
    if mapping is None:
        return key
    text = str(key)
    for candidate in (text, 'kind_' + text, 'dir_' + text):
        if candidate in mapping:
            return mapping[candidate]
    return text
