"""Django settings for the SuiteCRM-on-Django (MongoDB) project."""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent

UNFOLD = {
    # --------------------------------------------------
    # BRANDING
    # --------------------------------------------------
    "SITE_TITLE": "R&A Connects CRM",
    "SITE_HEADER": "R&A Connects",
    "SITE_SUBHEADER": "Customer Relationship Management",
    "SITE_URL": "/",
    "SITE_SYMBOL": "dashboard",

    "SITE_LOGO": {
        "light": lambda request: static("images/crm_logo1.png"),
        "dark": lambda request: static("images/crm_logo1.png"),
    },

    "SITE_ICON": lambda request: static("images/favicon.png"),

    # --------------------------------------------------
    # GENERAL APPEARANCE
    # --------------------------------------------------
    "BORDER_RADIUS": "10px",

    # Leave THEME unset so users can switch themes.
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "SHOW_BACK_BUTTON": True,
    "SHOW_UI_WARNINGS": False,

    # --------------------------------------------------
    # COLOUR PALETTE
    # --------------------------------------------------
    
    "COLORS": {
        "base": {
            "50": "249 251 253",
            "100": "243 247 250",
            "200": "226 234 240",
            "300": "205 217 226",
            "400": "145 163 178",
            "500": "100 120 137",
            "600": "72 91 107",
            "700": "48 65 80",
            "800": "29 46 61",
            "900": "18 34 48",
            "950": "10 23 35",
        },

        # R&A Connects - Ocean Blue
        "primary": {
            "50": "238 249 255",
            "100": "219 241 253",
            "200": "186 226 250",
            "300": "135 207 245",
            "400": "65 181 238",
            "500": "21 159 229",
            "600": "12 135 204",
            "700": "10 109 169",
            "800": "13 88 135",
            "900": "17 73 110",
            "950": "12 45 72",
        },

        # R&A Connects - Teal
        "secondary": {
            "50": "236 250 248",
            "100": "211 242 238",
            "200": "170 227 220",
            "300": "119 205 194",
            "400": "54 170 157",
            "500": "0 140 131",
            "600": "0 116 108",
            "700": "0 94 88",
            "800": "0 74 70",
            "900": "0 57 54",
            "950": "0 37 35",
        },

        # Warm Orange - Highlights
        "warning": {
            "50": "255 247 237",
            "100": "255 237 213",
            "200": "254 215 170",
            "300": "253 186 116",
            "400": "251 146 60",
            "500": "242 139 54",
            "600": "221 112 30",
            "700": "185 83 20",
            "800": "146 64 20",
            "900": "120 53 15",
            "950": "67 29 8",
        },

        "font": {
            "subtle-light": "var(--color-base-500)",
            "subtle-dark": "var(--color-base-400)",
            "default-light": "var(--color-base-700)",
            "default-dark": "var(--color-base-300)",
            "important-light": "var(--color-base-950)",
            "important-dark": "var(--color-base-50)",
        },

    },

    # --------------------------------------------------
    # SIDEBAR
    # --------------------------------------------------
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": _("WORKSPACE"),
                "separator": False,
                "collapsible": False,
                "items": [
                    {
                        "title": _("Dashboard"),
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                ],
            },
            {
                "title": _("CUSTOMER MANAGEMENT"),
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": _("Leads"),
                        "icon": "person_search",
                        "link": reverse_lazy("admin:crm_lead_changelist"),
                    },
                    {
                        "title": _("Contacts"),
                        "icon": "contacts",
                        "link": reverse_lazy("admin:crm_contact_changelist"),
                    },
                    {
                        "title": _("Accounts"),
                        "icon": "business",
                        "link": reverse_lazy("admin:crm_account_changelist"),
                    },
                    {
                        "title": _("Campaigns"),
                        "icon": "campaign",
                        "link": reverse_lazy("admin:crm_campaign_changelist"),
                    },
                    {
                        "title": _("Cases"),
                        "icon": "support_agent",
                        "link": reverse_lazy("admin:crm_case_changelist"),
                    },
                ],
            },
            {
                "title": _("SALES MANAGEMENT"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("Opportunities"),
                        "icon": "trending_up",
                        "link": reverse_lazy("admin:crm_opportunity_changelist"),
                    },
                    {
                        "title": _("Products"),
                        "icon": "inventory_2",
                        "link": reverse_lazy("admin:crm_product_changelist"),
                    },
                    {
                        "title": _("Quotes"),
                        "icon": "request_quote",
                        "link": reverse_lazy("admin:crm_quote_changelist"),
                    },
                    {
                        "title": _("Quote Lines"),
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:crm_quoteline_changelist"),
                    },
                ],
            },
            {
                "title": _("ACTIVITY & COMMUNICATION"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("Calls"),
                        "icon": "call",
                        "link": reverse_lazy("admin:crm_call_changelist"),
                    },
                    {
                        "title": _("Meetings"),
                        "icon": "calendar_month",
                        "link": reverse_lazy("admin:crm_meeting_changelist"),
                    },
                    {
                        "title": _("Tasks"),
                        "icon": "task_alt",
                        "link": reverse_lazy("admin:crm_task_changelist"),
                    },
                    {
                        "title": _("Notes"),
                        "icon": "sticky_note_2",
                        "link": reverse_lazy("admin:crm_note_changelist"),
                    },
                    {
                        "title": _("Documents"),
                        "icon": "folder_open",
                        "link": reverse_lazy("admin:crm_document_changelist"),
                    },
                    {
                        "title": _("Notifications"),
                        "icon": "notifications",
                        "link": reverse_lazy(
                            "admin:crm_notificationdevice_changelist"
                        ),
                    },
                ],
            },
            {
                "title": _("ADMINISTRATION"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("Users"),
                        "icon": "group",
                        "link": reverse_lazy("admin:auth_user_changelist"),
                    },
                    {
                        "title": _("Groups"),
                        "icon": "admin_panel_settings",
                        "link": reverse_lazy("admin:auth_group_changelist"),
                    },
                ],
            },
        ],
    },
}

def env_bool(name, default=False):
    return os.environ.get(name, "1" if default else "0").strip().lower() in ("1", "true", "yes", "on")


DEBUG = env_bool("DJANGO_DEBUG", True)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key-change-me"
    else:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY when DJANGO_DEBUG is off.")

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

INSTALLED_APPS = [
    "unfold",
    "config.apps.MongoAdminConfig",
    "config.apps.MongoAuthConfig",
    "config.apps.MongoContentTypesConfig",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crm.apps.CrmConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "crm.context.crm_globals",
            ],
        },
    },
]

# --- MongoDB -----------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django_mongodb_backend",
        "HOST": os.environ.get("MONGODB_URI", "mongodb+srv://lmesproject:Allahuakbar%4066@cluster0.sqbgeq4.mongodb.net/crm?retryWrites=true&w=majority"),
        "NAME": os.environ.get("MONGODB_NAME", "crm"),
    },
}
DEFAULT_AUTO_FIELD = "django_mongodb_backend.fields.ObjectIdAutoField"
MIGRATION_MODULES = {
    "admin": "mongo_migrations.admin",
    "auth": "mongo_migrations.auth",
    "contenttypes": "mongo_migrations.contenttypes",
}

# --- Auth --------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# --- i18n --------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "Asia/Kolkata")
USE_I18N = True
USE_TZ = True

# --- Static & media ----------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = Path(os.environ.get("CRM_MEDIA_ROOT", BASE_DIR / "media"))
MEDIA_URL = "media/"  # files are only served through an authenticated view
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# --- Security (production) ---------------------------------------------------
if not DEBUG:
    SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
    CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
    SECURE_CONTENT_TYPE_NOSNIFF = True

# --- CRM ---------------------------------------------------------------------
CRM_PAGE_SIZE = int(os.environ.get("CRM_PAGE_SIZE", "20"))
CRM_CURRENCY_SYMBOL = os.environ.get("CRM_CURRENCY_SYMBOL", "₹")
CRM_MAX_UPLOAD_MB = int(os.environ.get("CRM_MAX_UPLOAD_MB", "25"))

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO")},
}
