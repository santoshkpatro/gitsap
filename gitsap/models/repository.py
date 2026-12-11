from pathlib import Path
from urllib.parse import urlsplit

import pygit2
from django.db import models, transaction
from django.conf import settings
from django.urls import reverse
from django.utils.text import slugify
from django.core.exceptions import ValidationError

from gitsap.git import GitInstance
from gitsap.conf import site_settings
from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import RepositoryVisibility, RepositoryMembershipRole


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

    total_issues = models.IntegerField(default=0)
    total_open_issues = models.IntegerField(default=0)

    total_pull_requests = models.IntegerField(default=0)
    total_open_pull_requests = models.IntegerField(default=0)

    url = models.URLField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="gitsap.RepositoryMembership",
        related_name="member_repositories",
    )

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

    def get_absolute_url(self):
        """The repository's source page, /<owner>/<slug>/."""
        owner, slug = self.handle.split("/", 1)
        return reverse("repository-source-view", kwargs={"owner": owner, "slug": slug})

    @property
    def storage_path(self):
        """
        Absolute path of the bare repository on disk.

        Named by id, not handle, so renaming a repository, user or team
        never has to move it on disk.
        """
        return Path(site_settings.GIT_STORAGE_PATH) / f"{self.handle}.git"

    def init_bare_repository(self):
        """
        Create an empty bare git repository at storage_path, with HEAD
        pointing at default_branch.

        Raises pygit2.GitError if a repository already exists there, so an
        existing repository is never re-initialized by mistake.
        """
        return pygit2.init_repository(
            self.storage_path,
            bare=True,
            # MKPATH: create GIT_STORAGE_PATH too if it doesn't exist yet.
            # NO_REINIT: fail instead of touching an existing repository.
            flags=pygit2.enums.RepositoryInitFlag.MKPATH
            | pygit2.enums.RepositoryInitFlag.NO_REINIT,
            initial_head=self.default_branch,
            description=self.name,
        )

    @classmethod
    @transaction.atomic
    def new(cls, name, owner, owner_type, visibility=RepositoryVisibility.PRIVATE):
        if owner_type not in ("user", "team"):
            raise ValueError("owner_type must be either 'user' or 'team'.")

        owner_slug = owner.username if owner_type == "user" else owner.slug
        repo_slug = slugify(name)

        if not owner_slug or not repo_slug:
            raise ValidationError(
                "Repository name and owner must produce a valid slug."
            )

        handle = f"{owner_slug}/{repo_slug}"

        # Fail early if the handle already exists.
        if cls.objects.filter(handle=handle).exists():
            raise ValidationError(
                f"A repository with handle '{handle}' already exists."
            )

        repo = cls(name=name, visibility=visibility)
        if owner_type == "team":
            repo.team = owner
        else:
            repo.user = owner
        repo.save()
        if owner_type == "user":
            RepositoryMembership.objects.create(
                repository=repo, user=owner, role=RepositoryMembershipRole.OWNER
            )
        repo.init_bare_repository()
        return repo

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

    @property
    def git(self) -> GitInstance:
        return GitInstance(path=self.storage_path, default_branch=self.default_branch)


class RepositoryMembership(BaseUUIDTimestampModel):
    repository = models.ForeignKey(
        "gitsap.Repository", on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="repository_memberships",
    )
    role = models.CharField(
        max_length=64,
        choices=RepositoryMembershipRole.choices,
        default=RepositoryMembershipRole.COLLABORATOR,
    )

    class Meta:
        db_table = "repository_memberships"
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "user"],
                name="uq_repository_memberships_repository_user",
            )
        ]
