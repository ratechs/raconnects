from django.apps import AppConfig


class CrmConfig(AppConfig):
    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
    name = "crm"
    verbose_name = "CRM"

    def ready(self):
        from . import signals  # noqa: F401
