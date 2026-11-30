"""Access gate for the application modules under /app/.

Module pages show company data, so only two session states may open them:
- ERI sign-in (``eri_authenticated``), or
- guest mode (``is_guest``), which is the demo profile from ``/guest/``, or
- the developer/admin sign-in (``is_admin``) from ``/admin-login/``.

Anyone else (no session flags) is sent to the landing page, where the
entries are offered.
"""

from django.conf import settings
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin

APP_PREFIX = '/app/'


def has_app_access(request) -> bool:
    session = request.session
    return bool(
        session.get(settings.SESSION_ERI_KEY)
        or session.get(settings.SESSION_GUEST_KEY)
        or session.get(settings.SESSION_ADMIN_KEY)
    )


class AppAccessMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if not request.path.startswith(APP_PREFIX):
            return None
        if has_app_access(request):
            return None
        return redirect('home')
