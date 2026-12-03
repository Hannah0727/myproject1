from unittest.mock import Mock, patch

from django.core import mail
from django.core.mail import EmailMultiAlternatives
from django.test import TestCase, override_settings


@override_settings(
    EMAIL_BACKEND="apps.accounts.email_backend.ResendEmailBackend",
    RESEND_API_KEY="re_test_key",
    RESEND_FROM_EMAIL="揪命啊 <noreply@example.com>",
)
class ResendEmailBackendTests(TestCase):
    @patch("apps.accounts.email_backend.requests.post")
    def test_sends_plain_text_and_html_through_resend(self, post):
        post.return_value = Mock(status_code=200)
        message = EmailMultiAlternatives(
            "完成帳號啟用｜揪命啊",
            "請開啟：https://example.com/confirm/abc",
            "揪命啊 <noreply@example.com>",
            to=["member@example.com"],
            cc=["copy@example.com"],
            bcc=["private@example.com"],
        )
        message.attach_alternative(
            "<p>請<a href=\"https://example.com/confirm/abc\">完成驗證</a></p>",
            "text/html",
        )

        self.assertEqual(message.send(), 1)

        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer re_test_key")
        self.assertEqual(post.call_args.kwargs["json"], {
            "from": "揪命啊 <noreply@example.com>",
            "to": ["member@example.com"],
            "cc": ["copy@example.com"],
            "bcc": ["private@example.com"],
            "subject": "完成帳號啟用｜揪命啊",
            "text": "請開啟：https://example.com/confirm/abc",
            "html": "<p>請<a href=\"https://example.com/confirm/abc\">完成驗證</a></p>",
        })

    @override_settings(RESEND_API_KEY="")
    def test_missing_resend_configuration_raises_for_non_silent_send(self):
        with self.assertRaises(Exception):
            mail.send_mail("主旨", "內容", None, ["member@example.com"])

# Create your tests here.
