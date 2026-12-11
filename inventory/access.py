from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect

from .labels import labels_for
from core.i18n_labels import resolve_lang


def is_guest(request) -> bool:
    return bool(request.session.get(settings.SESSION_GUEST_KEY))


def guest_stop(request, redirect_to: str):
    if not is_guest(request):
        return None
    e = labels_for(resolve_lang(request))
    messages.error(request, e['guest_block'])
    return redirect(redirect_to)
