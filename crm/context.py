from django.conf import settings

from .permissions import can_create, role_of
from .registry import NAV


def crm_globals(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    match = getattr(request, "resolver_match", None)
    return {
        "nav": NAV,
        "current_module": match.kwargs.get("module") if match else None,
        "current_view": match.url_name if match else None,
        "currency": settings.CRM_CURRENCY_SYMBOL,
        "role": role_of(user),
        "user_can_create": can_create(user),
    }
