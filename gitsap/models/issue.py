from django.db import models
from django.conf import settings

from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import IssueState


class Issue(BaseUUIDTimestampModel):
    repository = models.ForeignKey(
        "gitsap.Repository", on_delete=models.CASCADE, related_name="issues"
    )
    number = models.IntegerField(blank=True)
    state = models.CharField(
        max_length=32, choices=IssueState.choices, default=IssueState.OPEN
    )
    summary = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="created_issues",
        on_delete=models.SET_NULL,
        null=True,
    )
    locked_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "issues"
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "number"], name="uq_issue_repository_number"
            )
        ]
