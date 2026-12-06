"""
Definitions of every site setting: its type and default value.

This is the single source of truth. A key that is not listed here cannot be
read or written through ``gitsap.conf.site_settings``. Keys are uppercase and
are stored uppercase in the ``site_settings`` table.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.conf import settings


@dataclass(frozen=True)
class Setting:
    type: type
    default: Any
    # If set, the value must be one of these.
    choices: tuple | None = None


DEFINITIONS: dict[str, Setting] = {
    "ALLOW_LOGIN": Setting(bool, True),
    "ALLOW_REGISTRATION": Setting(bool, False),
    "INSTANCE_NAME": Setting(str, "gitsap"),
    # Public base URL of this instance, no trailing slash. Used to build
    # absolute links: clone URLs, links in emails, etc.
    "APP_URL": Setting(str, "http://localhost:8000"),
    # SSH clone URLs. Empty SSH_HOST = the host name from APP_URL.
    "SSH_HOST": Setting(str, ""),
    "SSH_PORT": Setting(int, 22),
    "SSH_USER": Setting(str, "git"),
    # The organization running this instance (shown in the UI and emails).
    "ORGANIZATION_NAME": Setting(str, ""),
    "ORGANIZATION_DESCRIPTION": Setting(str, ""),
    "ORGANIZATION_WEBSITE": Setting(str, ""),
    "ORGANIZATION_EMAIL": Setting(str, ""),
    # Name of the logo file in media storage, e.g. "branding/logo.png".
    "ORGANIZATION_LOGO": Setting(str, ""),
    # Directory holding all bare git repositories. Can be a network mount.
    # Changing it does not move existing repositories: move them first.
    "GIT_STORAGE_PATH": Setting(str, str(Path(settings.BASE_DIR) / "repositories")),
    # Email (SMTP). While EMAIL_HOST is empty, emails are printed to the
    # console instead of sent. See gitsap.mail.SiteSettingsEmailBackend.
    "EMAIL_HOST": Setting(str, ""),
    "EMAIL_PORT": Setting(int, 587),
    "EMAIL_HOST_USER": Setting(str, ""),
    "EMAIL_HOST_PASSWORD": Setting(str, ""),
    "EMAIL_USE_TLS": Setting(bool, True),
    "EMAIL_USE_SSL": Setting(bool, False),
    "EMAIL_TIMEOUT": Setting(int, 10),
    "DEFAULT_FROM_EMAIL": Setting(str, "gitsap <noreply@localhost>"),
    # Media (uploaded files). "filesystem" stores under settings.MEDIA_ROOT;
    # "s3" uses the S3_* settings below. See gitsap.storage.
    # Switching does not move existing files: they stay where they were.
    "MEDIA_STORAGE": Setting(str, "filesystem", choices=("filesystem", "s3")),
    "S3_BUCKET_NAME": Setting(str, ""),
    "S3_REGION": Setting(str, ""),
    # For S3-compatible services (MinIO, Cloudflare R2, ...). Empty = AWS.
    "S3_ENDPOINT_URL": Setting(str, ""),
    # Empty keys = boto3's default credentials (env vars, IAM role, ...).
    "S3_ACCESS_KEY_ID": Setting(str, ""),
    "S3_SECRET_ACCESS_KEY": Setting(str, ""),
    # Prefix for every object key, e.g. "media/". Empty = bucket root.
    "S3_KEY_PREFIX": Setting(str, ""),
    # MinIO and some other S3-compatible services need path-style URLs.
    "S3_USE_PATH_STYLE": Setting(bool, False),
    # Files are served via signed URLs, valid for this many seconds.
    "S3_URL_EXPIRY": Setting(int, 3600),
}
