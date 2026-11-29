"""Shared test helpers (not a test module)."""

from django.conf import settings
from django.test import Client


def guest_client() -> Client:
    """Client in guest mode, the way a visitor gets in through /guest/."""
    client = Client()
    session = client.session
    session[settings.SESSION_GUEST_KEY] = True
    session.save()
    return client


def eri_client() -> Client:
    """Client signed in with ERI (session flags only, no E-IMZO call)."""
    client = Client()
    session = client.session
    session[settings.SESSION_ERI_KEY] = True
    session[settings.SESSION_GUEST_KEY] = False
    session[settings.SESSION_PROFILE_KEY] = {
        'reg_date': '01.01.2026',
        'tariff': 'ERI',
        'tariff_until': '01.01.2027',
        'payment_due': '—',
        'payment_phone': '+998 71 200 00 01',
        'telegram': 'https://t.me/finaccount_support',
        'company': 'Test LLC',
        'stir': '305556789',
        'pinfl': '12345678901234',
    }
    session.save()
    return client
