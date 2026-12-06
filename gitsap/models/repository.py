from pathlib import Path
from urllib.parse import urlsplit

from django.db import models
from django.conf import settings
from django.utils.text import slugify

from gitsap.conf import site_settings
from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import RepositoryVisibility


class Repository(BaseUUIDTimestampModel):
    name = models.CharField(max_length=128)
    handle = models.SlugField(blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="repositories",
        blank=True,
        null=True,
    )
    team = models.ForeignKey(
        "gitsap.Team",
        on_delete=models.CASCADE,
        related_name="repositories",
        blank=True,
        null=True,
    )
    visibility = models.CharField(
        max_length=32,
        choices=RepositoryVisibility.choices,
        default=RepositoryVisibility.PUBLIC,
    )
    default_branch = models.CharField(max_length=256, default="main")

    class Meta:
        db_table = "repositories"
        constraints = [
            models.UniqueConstraint(fields=["handle"], name="uq_repositories_handle"),
            models.CheckConstraint(
                condition=(
                    models.Q(user__isnull=False, team__isnull=True)
                    | models.Q(user__isnull=True, team__isnull=False)
                ),
                name="ck_repositories_exactly_one_owner",
            ),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding:
            if not self.handle:
                repo_slug = slugify(self.name)
                if self.team:
                    base_slug = self.team.slug
                else:
                    base_slug = self.user.username
                self.handle = f"{base_slug}/{repo_slug}"
        return super().save(*args, **kwargs)

    @property
    def owner_type(self):
        if self.user_id:
            return "user"
        return "team"

    @property
    def owner(self):
        if self.user_id:
            return self.user
        return self.team

    @property
    def storage_path(self):
        """
        Absolute path of the bare repository on disk.

        Named by id, not handle, so renaming a repository, user or team
        never has to move it on disk.
        """
        return Path(site_settings.GIT_STORAGE_PATH) / f"{self.id}.git"

    @property
    def https_url(self):
        return f"{site_settings.APP_URL.rstrip('/')}/{self.handle}.git"

    @property
    def ssh_url(self):
        host = site_settings.SSH_HOST or urlsplit(site_settings.APP_URL).hostname
        user = site_settings.SSH_USER
        port = site_settings.SSH_PORT
        if port == 22:
            # Short scp-style form: git@host:owner/repo.git
            return f"{user}@{host}:{self.handle}.git"
        return f"ssh://{user}@{host}:{port}/{self.handle}.git"
