from django.db import models

from gitsap.models.base import BaseUUIDTimestampModel


class PullRequest(BaseUUIDTimestampModel):
    repository = models.ForeignKey(
        "gitsap.Repository", on_delete=models.CASCADE, related_name="pull_requests"
    )
    pass