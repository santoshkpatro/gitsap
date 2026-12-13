from django.db import models
from django.conf import settings

from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import IssueState


class Issue(BaseUUIDTimestampModel):
    repository = models.ForeignKey(
        "gitsap.Repository", on_delete=models.CASCADE, related_name="issues"
    )
    thread = models.OneToOneField(
        "gitsap.Thread", on_delete=models.PROTECT, related_name="issue"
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

    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="gitsap.IssueAssignee",
        related_name="assigned_issues",
    )

    class Meta:
        db_table = "issues"
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "number"], name="uq_issue_repository_number"
            )
        ]


class IssueAssignee(BaseUUIDTimestampModel):
    issue = models.ForeignKey(
        "gitsap.Issue", on_delete=models.CASCADE, related_name="issue_assignees"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="issue_assignees",
    )

    class Meta:
        db_table = "issue_assignees"
        constraints = [
            models.UniqueConstraint(
                fields=["issue", "user"], name="uq_issue_assignees_issue_user"
            )
        ]
