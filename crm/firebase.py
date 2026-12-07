
import firebase_admin
from firebase_admin import credentials
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def initialize_firebase():
    try:
        return firebase_admin.get_app()

    except ValueError:
        service_account = (
            settings.BASE_DIR
            / "secrets"
            / "firebase-service-account.json"
        )

        if not service_account.exists():
            raise ImproperlyConfigured(
                "Firebase service account JSON file not found."
            )

        credential = credentials.Certificate(str(service_account))

        return firebase_admin.initialize_app(credential)


firebase_app = initialize_firebase()
