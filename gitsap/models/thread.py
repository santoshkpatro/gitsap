from django.db import models

from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import ThreadKind


class Thread(BaseUUIDTimestampModel):
    repository = models.ForeignKey("gitsap.Repository", on_delete=models.CASCADE, related_name="threads")
    kind = models.CharField(max_length=32, choices=ThreadKind.choices)
    locked_at = models.DateTimeField(null=True, blank=True)
    total_comments = models.IntegerField(default=0)

    class Meta:
        db_table = "threads"