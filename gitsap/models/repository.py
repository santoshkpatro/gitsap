from django.db import models
from django.conf import settings
from django.utils.text import slugify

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
