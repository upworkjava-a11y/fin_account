from django import template

from payments.services import money, som

register = template.Library()


@register.filter
def somf(value):
    if value in (None, ''):
        return '—'
    return som(value)


@register.filter
def dpd_tone(value):
    try:
        days = int(value or 0)
    except (TypeError, ValueError):
        days = 0
    if days <= 0:
        return 'ok'
    if days <= 7:
        return 'warn'
    return 'bad'


@register.filter
def klass_tone(value):
    return {'A': 'ok', 'B': 'warn', 'C': 'orange', 'D': 'bad'}.get(value, 'mute')


@register.filter
def plain(value):
    if value in (None, ''):
        return ''
    text = format(money(value), 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


@register.filter
def dmy(value):
    return value.strftime('%d.%m.%Y') if value else '—'


@register.filter
def iso(value):
    return value.strftime('%Y-%m-%d') if value else ''


@register.filter
def spaced(value):
    text = ''.join(ch for ch in str(value or '') if ch.isdigit())
    if not text:
        return value or '—'
    return ' '.join(text[i:i + 4] for i in range(0, len(text), 4))


@register.filter
def dash(value):
    return value if value not in (None, '') else '—'


@register.filter
def phone_view(value):
    raw = str(value or '').strip()
    digits = ''.join(ch for ch in raw if ch.isdigit())
    if len(digits) == 9:
        digits = '998' + digits
    if len(digits) == 12 and digits.startswith('998'):
        local = digits[3:]
        grouped = f'{local[0:2]} {local[2:5]} {local[5:7]} {local[7:9]}'
        return {'code': '+998', 'local': grouped, 'full': f'+998 {grouped}'}
    return {'code': '', 'local': raw, 'full': raw}
