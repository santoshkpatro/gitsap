from django.db import models
from django.conf import settings

from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import PullRequestState


class PullRequest(BaseUUIDTimestampModel):
    repository = models.ForeignKey(
        "gitsap.Repository", on_delete=models.CASCADE, related_name="pull_requests"
    )
    thread = models.OneToOneField(
        "gitsap.Thread",
        on_delete=models.PROTECT,
        related_name="pull_request",
    )
    number = models.IntegerField(blank=True)
    source_branch = models.CharField(max_length=256)
    target_branch = models.CharField(max_length=256)
    summary = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="created_pull_requests",
        on_delete=models.SET_NULL,
        null=True,
    )
    state = models.CharField(
        max_length=32, choices=PullRequestState.choices, default=PullRequestState.OPEN
    )
    locked_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "pull_requests"
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "number"],
                name="uq_pull_request_repository_number",
            )
        ]