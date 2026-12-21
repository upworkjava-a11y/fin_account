"""Access rules for the HR module."""

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect

# Shown to guests who try to send, sign or dismiss. Their draft is kept.
GUEST_BLOCK_TEXT = (
    'Bu amal faqat ro‘yxatdan o‘tgan kompaniya foydalanuvchisi uchun. '
    'Qoralama saqlanib qoladi.'
)


def is_guest(request) -> bool:
    return bool(request.session.get(settings.SESSION_GUEST_KEY))


def guest_stop(request, redirect_to):
    """Return a redirect (with an explanation) when the user is a guest, else None.

    Guests may fill in and preview everything. Sending, signing and dismissal need a
    registered company user, so those views call this first and stop.
    """
    if not is_guest(request):
        return None
    messages.error(request, GUEST_BLOCK_TEXT)
    return redirect(redirect_to)


def demo_seed(request):
    """Create the demo company only for guest sessions; registered users and admins see real data only."""
    if is_guest(request):
        from .models import ensure_hr_seed

        ensure_hr_seed()

