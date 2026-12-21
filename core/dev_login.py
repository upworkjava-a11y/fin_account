"""Developer-only sample sign-in for the website.

Sets the same session flags a real E-IMZO (ERI) sign-in sets, so registered-user
features can be tested locally. It is only routed when DEBUG is on (config/urls.py),
and it also needs FINACCOUNT_DEV_SAMPLE_LOGIN=1. Production settings (settings_pa)
run with DEBUG off, so the route does not exist there.
"""

import os
from datetime import date

from django.conf import settings
from django.http import Http404
from django.shortcuts import redirect
from django.views.decorators.http import require_safe

ENV_FLAG = 'FINACCOUNT_DEV_SAMPLE_LOGIN'

SAMPLE_PROFILE = {
    'tariff': 'ERI',
    'tariff_until': '08.10.2027',
    'payment_due': '—',
    'payment_phone': '+998 71 200 00 01',
    'telegram': 'https://t.me/finaccount_support',
    'company': 'Demo Korxona MChJ',
    'stir': '305556789',
    'pinfl': '12345678901234',
}


def sample_login_enabled() -> bool:
    return bool(settings.DEBUG) and os.environ.get(ENV_FLAG) == '1'


@require_safe
def dev_sample_login(request):
    if not sample_login_enabled():
        raise Http404
    request.session[settings.SESSION_GUEST_KEY] = False
    request.session[settings.SESSION_ERI_KEY] = True
    profile = dict(SAMPLE_PROFILE, reg_date=date.today().strftime('%d.%m.%Y'))
    request.session[settings.SESSION_PROFILE_KEY] = profile
    return redirect('/app/')
