from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def icon(name, size=None, cls=''):
    """Inline reference to a symbol in static/img/icons.svg (Lucide)."""
    if not name:
        return ''
    size_attr = format_html(' width="{0}" height="{0}"', size) if size else ''
    return format_html(
        '<svg class="fa-icon {}" aria-hidden="true" focusable="false"{}><use href="{}?v=2#i-{}"></use></svg>',
        cls,
        size_attr,
        static('img/icons.svg'),
        name,
    )
