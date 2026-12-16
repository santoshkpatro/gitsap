from django.core.cache import cache
from django.core.validators import MaxValueValidator
from django.core.exceptions import FieldDoesNotExist
from django.db import DatabaseError, models, transaction

from gitsap.models.choices import MediaStorage


class LazyConfig:
    """
    Config.load: read a site setting by its uppercase name.

        Config.load.EMAIL_HOST  # the email_host column of the current row

    Nothing is read until an attribute is accessed, and every access goes
    through the cache, so a change saved by one process is seen by the
    others. Read inside functions or views, never at import time.
    """

    CACHE_KEY = "config"

    def __getattr__(self, name):
        # Names are uppercase. Anything else (e.g. Django probing for
        # contribute_to_class while building the model) isn't a setting,
        # and must not touch the cache or database.
        if not name.isupper():
            raise AttributeError(name)
        field = name.lower()
        values = self.values()
        if field not in values:
            raise AttributeError(f"Unknown setting: {name}")
        return values[field]

    def __setattr__(self, name, value):
        raise AttributeError(
            "Config.load is read-only: use Config.update(email_host=...) instead."
        )

    def __dir__(self):
        return [field.name.upper() for field in Config.setting_fields()]

    def values(self):
        """{column: value} for every setting, from the cache or the table."""
        values = cache.get(self.CACHE_KEY)
        if values is not None:
            return values
        try:
            row = Config.current()
        except DatabaseError:
            # Table not created yet (fresh install, running migrate): use
            # the defaults, and don't cache them, so real values load later.
            return {field.name: field.get_default() for field in Config.setting_fields()}
        values = {field.name: getattr(row, field.attname) for field in Config.setting_fields()}
        cache.set(self.CACHE_KEY, values, None)
        return values

    def clear(self):
        cache.delete(self.CACHE_KEY)


class Config(models.Model):
    """
    Site-wide settings, editable at runtime: one column per setting, with the
    default in the column definition. Read them with Config.load.NAME (see
    LazyConfig); change them with Config.update():

        Config.update(email_host="smtp.example.com", email_port=465)

    The table is append-only: rows are never edited. Every update inserts a
    new row with the old values plus the changes, so the newest row is the
    current config and the older rows are the history of every change.

    Adding a setting = adding a column (and a migration).
    Secrets (passwords, keys) are stored as plain text for now.
    """

    # Access
    allow_login = models.BooleanField(default=True)
    allow_registration = models.BooleanField(default=False)

    # Instance
    instance_name = models.CharField(max_length=128, default="gitsap")
    # Public base URL of this instance, no trailing slash. Used to build
    # absolute links: clone URLs, links in emails, etc.
    app_url = models.URLField(max_length=255, default="http://localhost:8000")

    # SSH clone URLs. Empty ssh_host = the host name from app_url.
    ssh_host = models.CharField(max_length=255, blank=True, default="")
    ssh_port = models.PositiveIntegerField(default=22, validators=[MaxValueValidator(65535)])
    ssh_user = models.CharField(max_length=64, default="git")

    # The organization running this instance (shown in the UI and emails).
    organization_name = models.CharField(max_length=255, blank=True, default="")
    organization_description = models.TextField(blank=True, default="")
    organization_website = models.URLField(max_length=255, blank=True, default="")
    organization_email = models.EmailField(blank=True, default="")
    # Name of the logo file in media storage, e.g. "branding/logo.png".
    organization_logo = models.CharField(max_length=255, blank=True, default="")

    # Directory holding all bare git repositories. Can be a network mount.
    # /var/lib/<app> is where Linux services keep their data. The directory
    # must exist and be writable by the user gitsap runs as.
    # Changing it does not move existing repositories: move them first.
    git_storage_path = models.CharField(max_length=1024, default="/var/lib/gitsap/repositories")

    # Email (SMTP). While email_host is empty, emails are printed to the
    # console instead of sent. See gitsap.mail.ConfigEmailBackend.
    email_host = models.CharField(max_length=255, blank=True, default="")
    email_port = models.PositiveIntegerField(default=587, validators=[MaxValueValidator(65535)])
    email_host_user = models.CharField(max_length=255, blank=True, default="")
    email_host_password = models.CharField(max_length=255, blank=True, default="")
    email_use_tls = models.BooleanField(default=True)
    email_use_ssl = models.BooleanField(default=False)
    email_timeout = models.PositiveIntegerField(default=10)
    default_from_email = models.CharField(max_length=255, default="gitsap <noreply@localhost>")

    # Media (uploaded files). "filesystem" stores under settings.MEDIA_ROOT;
    # "s3" uses the s3_* columns below. See gitsap.storage.
    # Switching does not move existing files: they stay where they were.
    media_storage = models.CharField(max_length=16, choices=MediaStorage.choices, default=MediaStorage.FILESYSTEM)
    s3_bucket_name = models.CharField(max_length=255, blank=True, default="")
    s3_region = models.CharField(max_length=64, blank=True, default="")
    # For S3-compatible services (MinIO, Cloudflare R2, ...). Empty = AWS.
    s3_endpoint_url = models.URLField(max_length=255, blank=True, default="")
    # Empty keys = boto3's default credentials (env vars, IAM role, ...).
    s3_access_key_id = models.CharField(max_length=255, blank=True, default="")
    s3_secret_access_key = models.CharField(max_length=255, blank=True, default="")
    # Prefix for every object key, e.g. "media/". Empty = bucket root.
    s3_key_prefix = models.CharField(max_length=255, blank=True, default="")
    # MinIO and some other S3-compatible services need path-style URLs.
    s3_use_path_style = models.BooleanField(default=False)
    # Files are served via signed URLs, valid for this many seconds.
    s3_url_expiry = models.PositiveIntegerField(default=3600)

    # When this version of the config was saved.
    created_at = models.DateTimeField(auto_now_add=True)

    load = LazyConfig()

    class Meta:
        db_table = "config"
        verbose_name_plural = "config"

    def __str__(self):
        return f"Config #{self.pk}"

    def save(self, *args, **kwargs):
        # Rows are history: never change one, add a new one (Config.update).
        if not self._state.adding:
            raise ValueError("Config rows are never edited: use Config.update(...) instead.")
        super().save(*args, **kwargs)
        Config.load.clear()

    @classmethod
    def current(cls):
        """The newest row. The first call ever creates it from the column defaults."""
        row = cls.objects.order_by("-id").first()
        if row is None:
            row = cls.objects.create()
        return row

    @classmethod
    def update(cls, **changes):
        """
        Change settings by adding a new row: the current values, with these
        changes. Returns the new current row (or the current one, unchanged,
        when nothing differs). Raises ValidationError for invalid values.

            Config.update(email_host="smtp.example.com", email_use_tls=True)
        """
        names = {field.name for field in cls.setting_fields()}
        unknown = set(changes) - names
        if unknown:
            raise FieldDoesNotExist(f"Unknown settings: {', '.join(sorted(unknown))}")

        with transaction.atomic():
            # Lock the newest row, so two updates at once can't both build on
            # it and one silently drop the other's change.
            current = cls.objects.select_for_update().order_by("-id").first() or cls.current()
            values = {name: getattr(current, name) for name in names}
            if all(values[name] == value for name, value in changes.items()):
                return current

            row = cls(**{**values, **changes})
            row.full_clean(exclude=["created_at"])
            row.save()
        return row

    @classmethod
    def setting_fields(cls):
        """Every column except the id and created_at."""
        return [
            field
            for field in cls._meta.concrete_fields
            if not field.primary_key and field.name != "created_at"
        ]
