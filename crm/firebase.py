
import os
import logging
from pathlib import Path

import firebase_admin
from firebase_admin import credentials
from django.conf import settings


logger = logging.getLogger(__name__)


def initialize_firebase():
    """
    Initialize Firebase when credentials are available.

    Firebase is optional during application startup.
    If credentials are missing or invalid, Django can still start,
    but push notifications will not be available.
    """

    try:
        # Reuse an already initialized Firebase app.
        try:
            return firebase_admin.get_app()
        except ValueError:
            pass

        # First check the environment variable.
        credential_path = os.getenv("FIREBASE_CREDENTIALS_PATH")

        if credential_path:
            service_account = Path(credential_path)
        else:
            # Local development fallback.
            service_account = (
                Path(settings.BASE_DIR)
                / "secrets"
                / "firebase-service-account.json"
            )

        if not service_account.is_file():
            logger.warning(
                "Firebase credentials not found. "
                "Push notifications are disabled."
            )
            return None

        credential = credentials.Certificate(str(service_account))

        app = firebase_admin.initialize_app(credential)

        logger.info("Firebase initialized successfully.")

        return app

    except Exception:
        logger.exception(
            "Firebase initialization failed. "
            "Push notifications are disabled."
        )
        return None


firebase_app = initialize_firebase()
