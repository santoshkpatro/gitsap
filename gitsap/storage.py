"""
Media storage chosen and configured from site settings.

settings.STORAGES["default"] points at SiteSettingsStorage. On every call it
looks at site_settings.MEDIA_STORAGE and hands the call to either Django's
FileSystemStorage (settings.MEDIA_ROOT) or S3Storage (S3_* site settings),
so the choice can change at runtime without a restart.

Switching MEDIA_STORAGE does not move existing files: files saved before
the switch stay in the old place and their URLs stop working.
"""

import mimetypes
import posixpath
from functools import lru_cache
from tempfile import SpooledTemporaryFile

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from django.core.files.base import File
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible

from gitsap.conf import site_settings


@lru_cache(maxsize=4)
def _s3_client(region, endpoint_url, access_key_id, secret_access_key, path_style):
    # Creating a boto3 client is slow, so reuse one per configuration.
    # Changing any S3 site setting gives a new cache key, hence a new client.
    return boto3.client(
        "s3",
        region_name=region or None,
        endpoint_url=endpoint_url or None,
        aws_access_key_id=access_key_id or None,
        aws_secret_access_key=secret_access_key or None,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path" if path_style else "auto"},
        ),
    )


class S3Storage(Storage):
    """Minimal Django storage on top of boto3."""

    def __init__(self, client, bucket, key_prefix="", url_expiry=3600):
        self.client = client
        self.bucket = bucket
        self.key_prefix = key_prefix
        self.url_expiry = url_expiry

    def _key(self, name):
        return posixpath.join(self.key_prefix, name) if self.key_prefix else name

    def _head(self, name):
        return self.client.head_object(Bucket=self.bucket, Key=self._key(name))

    def _open(self, name, mode="rb"):
        if "w" in mode or "a" in mode or "+" in mode:
            raise ValueError("S3Storage only supports opening files for reading.")
        body = SpooledTemporaryFile(max_size=10 * 1024 * 1024)
        self.client.download_fileobj(self.bucket, self._key(name), body)
        body.seek(0)
        return File(body, name=name)

    def _save(self, name, content):
        content.seek(0)
        content_type = (
            getattr(content, "content_type", None)
            or mimetypes.guess_type(name)[0]
            or "application/octet-stream"
        )
        self.client.put_object(
            Bucket=self.bucket,
            Key=self._key(name),
            Body=content,
            ContentType=content_type,
        )
        return name

    def delete(self, name):
        self.client.delete_object(Bucket=self.bucket, Key=self._key(name))

    def exists(self, name):
        try:
            self._head(name)
        except ClientError as error:
            if error.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
                return False
            raise
        return True

    def size(self, name):
        return self._head(name)["ContentLength"]

    def get_modified_time(self, name):
        return self._head(name)["LastModified"]

    def url(self, name):
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": self._key(name)},
            ExpiresIn=self.url_expiry,
        )

    def listdir(self, path):
        prefix = self._key(path).rstrip("/")
        prefix = f"{prefix}/" if prefix else ""
        dirs, files = [], []
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(
            Bucket=self.bucket, Prefix=prefix, Delimiter="/"
        ):
            for entry in page.get("CommonPrefixes", []):
                dirs.append(entry["Prefix"][len(prefix) :].rstrip("/"))
            for entry in page.get("Contents", []):
                files.append(entry["Key"][len(prefix) :])
        return dirs, files


def _current_backend():
    if site_settings.MEDIA_STORAGE == "s3":
        if not site_settings.S3_BUCKET_NAME:
            raise RuntimeError(
                "MEDIA_STORAGE is 's3' but S3_BUCKET_NAME is not set."
            )
        client = _s3_client(
            site_settings.S3_REGION,
            site_settings.S3_ENDPOINT_URL,
            site_settings.S3_ACCESS_KEY_ID,
            site_settings.S3_SECRET_ACCESS_KEY,
            site_settings.S3_USE_PATH_STYLE,
        )
        return S3Storage(
            client,
            bucket=site_settings.S3_BUCKET_NAME,
            key_prefix=site_settings.S3_KEY_PREFIX,
            url_expiry=site_settings.S3_URL_EXPIRY,
        )
    # Uses settings.MEDIA_ROOT and settings.MEDIA_URL.
    return FileSystemStorage()


@deconstructible(path="gitsap.storage.SiteSettingsStorage")
class SiteSettingsStorage(Storage):
    """Sends each call to the backend selected by site_settings.MEDIA_STORAGE."""

    def open(self, name, mode="rb"):
        return _current_backend().open(name, mode)

    def save(self, name, content, max_length=None):
        return _current_backend().save(name, content, max_length=max_length)

    def delete(self, name):
        return _current_backend().delete(name)

    def exists(self, name):
        return _current_backend().exists(name)

    def size(self, name):
        return _current_backend().size(name)

    def url(self, name):
        return _current_backend().url(name)

    def listdir(self, path):
        return _current_backend().listdir(path)

    def path(self, name):
        # Only the filesystem backend has local paths; S3 raises
        # NotImplementedError, as Django expects.
        return _current_backend().path(name)

    def get_available_name(self, name, max_length=None):
        return _current_backend().get_available_name(name, max_length=max_length)

    def get_accessed_time(self, name):
        return _current_backend().get_accessed_time(name)

    def get_created_time(self, name):
        return _current_backend().get_created_time(name)

    def get_modified_time(self, name):
        return _current_backend().get_modified_time(name)
