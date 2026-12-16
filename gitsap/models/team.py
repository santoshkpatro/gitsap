from django.db import models
from django.conf import settings
from django.urls import reverse


from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import RepoBaseRole


class Team(BaseUUIDTimestampModel):
    name = models.CharField(max_length=128)
    slug = models.SlugField(max_length=128)
    repositories_count = models.IntegerField(default=0)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_teams"
    )

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="gitsap.TeamMembership", related_name="teams"
    )

    class Meta:
        db_table = "teams"

    @property
    def avatar_url(self):
        """The team's generated avatar, drawn from its slug (see UserAvatarService)."""
        from gitsap.services.user_avatar_service import UserAvatarService

        url = reverse("accounts-avatar-view", kwargs={"username": self.slug})
        return f"{url}?v={UserAvatarService.VERSION}"
        constraints = [models.UniqueConstraint(fields=["slug"], name="uq_teams_slug")]


class TeamMembership(BaseUUIDTimestampModel):
    team = models.ForeignKey(
        "gitsap.Team", on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_memberships",
    )
    role = models.CharField(
        max_length=64,
        choices=RepoBaseRole.choices,
        default=RepoBaseRole.COLLABORATOR,
    )

    class Meta:
        db_table = "team_memberships"
        constraints = [
            models.UniqueConstraint(
                fields=["team", "user"], name="uq_team_memberships_team_user"
            )
        ]
