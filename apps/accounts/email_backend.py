"""Resend-backed Django email delivery for transactional messages."""

import requests
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


class ResendEmailBackend(BaseEmailBackend):
    """Deliver Django email messages through the Resend Email API."""

    endpoint = "https://api.resend.com/emails"

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        api_key = settings.RESEND_API_KEY
        sender = settings.RESEND_FROM_EMAIL
        if not api_key or not sender:
            if self.fail_silently:
                return 0
            raise ImproperlyConfigured(
                "RESEND_API_KEY and RESEND_FROM_EMAIL must be configured."
            )

        sent_count = 0
        for message in email_messages:
            if not message.recipients():
                continue
            try:
                payload = {
                    "from": message.from_email or sender,
                    "to": message.to,
                    "subject": message.subject,
                    "text": message.body,
                }
                if message.cc:
                    payload["cc"] = message.cc
                if message.bcc:
                    payload["bcc"] = message.bcc
                for alternative in getattr(message, "alternatives", []):
                    if alternative.mimetype == "text/html":
                        payload["html"] = alternative.content
                        break
                response = requests.post(
                    self.endpoint,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json=payload,
                    timeout=20,
                )
                response.raise_for_status()
            except (requests.RequestException, ValueError):
                if self.fail_silently:
                    continue
                raise
            sent_count += 1
        return sent_count
