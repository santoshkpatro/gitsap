from django.conf import settings
from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend

from gitsap.conf import site_settings


class SiteSettingsEmailBackend(SMTPEmailBackend):
    """
    SMTP backend configured from site settings (EMAIL_* keys) instead of
    settings.py, so email can be set up from the admin UI.

    Django creates a new backend instance for each send, so a change to
    the site settings applies to the next email without a restart.

    While EMAIL_HOST is empty, messages are printed to the console instead.
    """

    def __init__(self, **kwargs):
        kwargs.update(
            host=site_settings.EMAIL_HOST,
            port=site_settings.EMAIL_PORT,
            username=site_settings.EMAIL_HOST_USER,
            password=site_settings.EMAIL_HOST_PASSWORD,
            use_tls=site_settings.EMAIL_USE_TLS,
            use_ssl=site_settings.EMAIL_USE_SSL,
            timeout=site_settings.EMAIL_TIMEOUT,
        )
        super().__init__(**kwargs)

    def send_messages(self, email_messages):
        from_email = site_settings.DEFAULT_FROM_EMAIL
        for message in email_messages:
            # Messages sent without an explicit sender get
            # settings.DEFAULT_FROM_EMAIL; use the site setting instead.
            if message.from_email == settings.DEFAULT_FROM_EMAIL:
                message.from_email = from_email

        if not self.host:
            return ConsoleEmailBackend(alias=self.alias).send_messages(
                email_messages
            )
        return super().send_messages(email_messages)
