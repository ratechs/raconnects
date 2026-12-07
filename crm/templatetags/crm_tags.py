from decimal import Decimal
from django import template
from django.conf import settings
from django.db import models
from django.template.defaultfilters import linebreaksbr
from django.urls import reverse
from django.utils import timezone

from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe
from django.templatetags.static import static

from .. import registry

register = template.Library()

LOGO = static("images/crm_logo1.png")

ICONS = {
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    "accounts": '<rect x="4" y="3" width="10" height="18" rx="1.5"/><path d="M14 9h4a2 2 0 0 1 2 2v10h-6M8 7h2M8 11h2M8 15h2"/>',
    "contacts": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
    "leads": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "opportunities": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "cases": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M5.6 5.6l3.5 3.5M14.9 14.9l3.5 3.5M18.4 5.6l-3.5 3.5M9.1 14.9l-3.5 3.5"/>',
    "tasks": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 12l3 3 5-6"/>',
    "calls": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    "meetings": '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-6 7-6s7 2.5 7 6"/><circle cx="17" cy="9" r="2.5"/><path d="M18 14c2.5.3 4 2 4 5"/>',
    "notes": '<path d="M6 3h8l5 5v13H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "documents": '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "campaigns": '<path d="M3 11v3a1 1 0 0 0 1 1h3l8 4V6L7 10H4a1 1 0 0 0-1 1z"/><path d="M19 9a4 4 0 0 1 0 6"/>',
    "products": '<path d="M12 3l9 4.5v9L12 21l-9-4.5v-9z"/><path d="M3 7.5l9 4.5 9-4.5M12 12v9"/>',
    "quotes": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2.5"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/>',
    "moon": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "download": '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    "upload": '<path d="M12 20V9M7 13l5-5 5 5M5 4h14"/>',
    "board": '<rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="10" rx="1.5"/><rect x="17" y="4" width="4" height="13" rx="1.5"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "edit": '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "chevron-left": '<path d="M15 5l-7 7 7 7"/>',
    "chevron-right": '<path d="M9 5l7 7-7 7"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
}

MONEY_FIELDS = {"amount", "annual_revenue", "budget", "actual_cost", "expected_revenue", "price", "cost",
                "subtotal", "total", "unit_price"}
BADGE_FIELDS = {"status", "stage", "priority", "doc_status"}
GREEN = {"closed won", "held", "completed", "active", "closed accepted", "confirmed", "converted", "complete",
         "closed"}
RED = {"closed lost", "dead", "rejected", "not held", "duplicate", "expired", "high", "p1", "closed dead"}
AMBER = {"in progress", "in process", "pending input", "negotiation/review", "proposal/price quote", "medium", "p2",
         "assigned", "deferred", "on hold", "delivered", "draft", "planning", "perception analysis",
         "id. decision makers", "value proposition", "negotiation"}
BLUE = {"new", "planned", "prospecting", "qualification", "needs analysis", "low", "p3", "not started", "recycled"}


@register.simple_tag
def icon(name, size=18):
    inner = ICONS.get(name, "")
    return mark_safe(
        f'<svg class="icon" width="{int(size)}" height="{int(size)}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{inner}</svg>')


@register.simple_tag
def murl(name, module, pk=None):
    kwargs = {"module": module}
    if pk is not None:
        kwargs["pk"] = str(pk)
    return reverse(name, kwargs=kwargs)


def badge_class(value):
    v = str(value).lower()
    if v in RED:
        return "red"
    if v in GREEN:
        return "green"
    if v in AMBER:
        return "amber"
    if v in BLUE:
        return "blue"
    return "gray"


def money(value):
    if value is None:
        return "—"
    return f"{settings.CRM_CURRENCY_SYMBOL}{Decimal(value):,.2f}"


@register.filter(name="money")
def money_filter(value):
    return money(value)


@register.filter
def initials(user):
    name = (user.get_full_name() or user.username) if user else "?"
    parts = name.split()
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


@register.filter
def display_name(user):
    return (user.get_full_name() or user.username) if user else ""


@register.filter
def badge(value):
    return badge_class(value)


@register.filter
def is_textarea(bound_field):
    return bound_field.field.widget.__class__.__name__ in ("Textarea", "ClearableFileInput")


@register.simple_tag
def fval(obj, name):
    """Render a field value with type-aware formatting (badges, links, money, dates)."""
    field = obj._meta.get_field(name)
    value = getattr(obj, name)
    if value is None or value == "":
        return mark_safe('<span class="muted">—</span>')

    if field.is_relation and field.many_to_one:
        mod = registry.by_model(field.related_model)
        if mod:
            url = reverse("detail", kwargs={"module": mod.key, "pk": str(value.pk)})
            return format_html('<a href="{}">{}</a>', url, str(value))
        return format_html('<span class="who"><i>{}</i>{}</span>', initials(value), display_name(value))
    if field.choices:
        text = getattr(obj, f"get_{name}_display")()
        if name in BADGE_FIELDS:
            return format_html('<span class="badge {}">{}</span>', badge_class(value), text)
        return text
    if isinstance(field, models.BooleanField):
        return format_html('<span class="badge {}">{}</span>', "green" if value else "gray", "Yes" if value else "No")
    if isinstance(field, models.DateTimeField):
        return timezone.localtime(value).strftime("%d %b %Y, %H:%M")
    if isinstance(field, models.DateField):
        return value.strftime("%d %b %Y")
    if name in MONEY_FIELDS:
        return money(value)
    if isinstance(field, models.URLField):
        return format_html('<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>', value, value)
    if isinstance(field, models.EmailField):
        return format_html('<a href="mailto:{}">{}</a>', value, value)
    if isinstance(field, models.TextField):
        return mark_safe(linebreaksbr(escape(value)))
    return value


@register.simple_tag
def get_logo():
    return LOGO