from django.conf import settings
from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend



class ConfigEmailBackend(SMTPEmailBackend):
    """
    SMTP backend configured from Config.load.EMAIL_* (the config table) instead of
    settings.py, so email can be set up from the admin UI.

    Django creates a new backend instance for each send, so a change to
    the site settings applies to the next email without a restart.

    While EMAIL_HOST is empty, messages are printed to the console instead.
    """

    def __init__(self, **kwargs):
        from gitsap.models import Config

        kwargs.update(
            host=Config.load.EMAIL_HOST,
            port=Config.load.EMAIL_PORT,
            username=Config.load.EMAIL_HOST_USER,
            password=Config.load.EMAIL_HOST_PASSWORD,
            use_tls=Config.load.EMAIL_USE_TLS,
            use_ssl=Config.load.EMAIL_USE_SSL,
            timeout=Config.load.EMAIL_TIMEOUT,
        )
        super().__init__(**kwargs)

    def send_messages(self, email_messages):
        from gitsap.models import Config

        from_email = Config.load.DEFAULT_FROM_EMAIL
        for message in email_messages:
            # Messages sent without an explicit sender get
            # settings.DEFAULT_FROM_EMAIL; use the site setting instead.
            if message.from_email == settings.DEFAULT_FROM_EMAIL:
                message.from_email = from_email

        if not self.host:
            return ConsoleEmailBackend(alias=self.alias).send_messages(email_messages)
        return super().send_messages(email_messages)
