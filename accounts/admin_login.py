"""Developer / admin sign-in.

The admin account opens every module under ``/app/`` with no restrictions: it sets the
same flags as a registered ERI user (so nothing treats it as a guest) plus its own
``is_admin`` marker. The UI is the normal user UI.

Credentials come from ``.env`` (``FINACCOUNT_ADMIN_LOGIN`` and
``FINACCOUNT_ADMIN_PASSWORD_HASH``), never from the repository. If either is empty,
the sign-in is switched off. Failed attempts are counted per client address and the
address is locked out for a while after too many.
"""

import hmac
from datetime import date

from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from core.i18n_labels import get_labels, resolve_lang


def admin_profile() -> dict:
    return {
        'reg_date': date.today().strftime('%d.%m.%Y'),
        'tariff': 'Admin / Developer',
        'tariff_until': '—',
        'payment_due': '—',
        'payment_phone': '+998 71 200 00 01',
        'telegram': 'https://t.me/finaccount_support',
        'company': 'FinAccount (Admin)',
        'stir': '305556789',
        'pinfl': '12345678901234',
    }


def is_configured() -> bool:
    return bool(settings.ADMIN_LOGIN and settings.ADMIN_PASSWORD_HASH)


def client_ip(request) -> str:
    """Address used for the lockout counter.

    Behind a proxy (production sets SECURE_PROXY_SSL_HEADER) the last X-Forwarded-For
    entry is the one the proxy itself added, so a client cannot fake it.
    """
    if getattr(settings, 'SECURE_PROXY_SSL_HEADER', None):
        parts = [p.strip() for p in request.META.get('HTTP_X_FORWARDED_FOR', '').split(',') if p.strip()]
        if parts:
            return parts[-1]
    return request.META.get('REMOTE_ADDR', '') or 'unknown'


def _fail_key(ip: str) -> str:
    return f'admin-login-fails:{ip}'


def is_locked(ip: str) -> bool:
    return cache.get(_fail_key(ip), 0) >= settings.ADMIN_LOGIN_MAX_FAILS


def register_fail(ip: str) -> None:
    key = _fail_key(ip)
    cache.add(key, 0, settings.ADMIN_LOGIN_LOCK_SECONDS)
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, settings.ADMIN_LOGIN_LOCK_SECONDS)


def clear_fails(ip: str) -> None:
    cache.delete(_fail_key(ip))


def credentials_ok(login: str, password: str) -> bool:
    # Both checks always run, so the response time does not reveal which one failed.
    password_ok = check_password(password, settings.ADMIN_PASSWORD_HASH)
    login_ok = hmac.compare_digest(login.encode('utf-8'), settings.ADMIN_LOGIN.encode('utf-8'))
    return password_ok and login_ok


def open_admin_session(request) -> None:
    request.session.cycle_key()  # new session id on sign-in (no session fixation)
    request.session[settings.SESSION_GUEST_KEY] = False
    request.session[settings.SESSION_ERI_KEY] = True
    request.session[settings.SESSION_ADMIN_KEY] = True
    request.session[settings.SESSION_PROFILE_KEY] = admin_profile()
    request.session.set_expiry(settings.ADMIN_SESSION_SECONDS)


@never_cache
@require_http_methods(['GET', 'POST'])
def admin_login(request):
    if request.session.get(settings.SESSION_ADMIN_KEY):
        return redirect('app_dashboard')

    t = get_labels(resolve_lang(request))
    context = {'error': '', 'login': '', 'configured': is_configured()}
    status = 200

    if request.method == 'POST':
        ip = client_ip(request)
        login = (request.POST.get('login') or '').strip()
        password = request.POST.get('password') or ''
        context['login'] = login
        if is_locked(ip):
            context['error'] = t['admin_err_locked']
            status = 429
        elif not is_configured():
            context['error'] = t['admin_err_off']
        elif credentials_ok(login, password):
            clear_fails(ip)
            open_admin_session(request)
            return redirect('app_dashboard')
        else:
            register_fail(ip)
            context['error'] = t['admin_err_bad']
            if is_locked(ip):
                context['error'] = t['admin_err_locked']
                status = 429

    return render(request, 'accounts/admin_login.html', context, status=status)
