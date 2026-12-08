
import logging

from firebase_admin import messaging

from .firebase import firebase_app
from .models import NotificationDevice


logger = logging.getLogger(__name__)


def send_push_notification(user, title, body, data=None):

    # Firebase is optional. Skip notifications if it is not configured.
    if firebase_app is None:
        logger.warning(
            "Push notification skipped: Firebase is not initialized."
        )
        return 0

    devices = NotificationDevice.objects.filter(
        user=user,
        is_active=True
    )

    sent_count = 0

    for device in devices:
        try:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data={
                    str(key): str(value)
                    for key, value in (data or {}).items()
                },
                token=device.token,
            )

            messaging.send(
                message,
                app=firebase_app
            )

            sent_count += 1

        except messaging.UnregisteredError:
            # Firebase says this browser token is no longer valid.
            device.is_active = False
            device.save(update_fields=["is_active"])

        except Exception:
            logger.exception(
                "Failed to send notification to device %s",
                device.pk
            )

    return sent_count
