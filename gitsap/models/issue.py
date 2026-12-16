from django.db import models, transaction
from django.conf import settings
from django.urls import reverse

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

    def get_absolute_url(self):
        """The issue's page, /<owner>/<slug>/issues/<number>/."""
        owner, slug = self.repository.handle.split("/", 1)
        return reverse("issue-detail-view", kwargs={"owner": owner, "slug": slug, "number": self.number})

    def save(self, *args, **kwargs):
        if not self._state.adding:
            return super().save(*args, **kwargs)

        with transaction.atomic():
            # Bump the repository's counters first: the UPDATE locks the
            # repository row until this transaction ends, so two issues
            # created at the same time can't both read the same last number.
            repository = self.repository
            repository.total_issues = models.F("total_issues") + 1
            if self.state == IssueState.OPEN:
                repository.total_open_issues = models.F("total_open_issues") + 1
            repository.save(
                update_fields=["total_issues", "total_open_issues", "updated_at"]
            )
            repository.refresh_from_db(fields=["total_issues", "total_open_issues"])

            if not self.number:
                last = (
                    Issue.objects.filter(repository=repository)
                    .order_by("-number")
                    .values_list("number", flat=True)
                    .first()
                )
                self.number = (last or 0) + 1
            return super().save(*args, **kwargs)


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
