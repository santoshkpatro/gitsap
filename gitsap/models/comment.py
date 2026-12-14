from django.db import models, transaction
from django.conf import settings

from gitsap.models.base import BaseUUIDTimestampModel
from gitsap.models.choices import CommentKind


class Comment(BaseUUIDTimestampModel):
    thread = models.ForeignKey(
        "gitsap.Thread", on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    kind = models.CharField(max_length=16, choices=CommentKind.choices)
    message_body = models.TextField(blank=True)
    action_body = models.JSONField(blank=True)
    edited_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "comments"
        indexes = [models.Index(fields=["thread", "created_at"])]

    def save(self, *args, **kwargs):
        if not self._state.adding or self.kind != CommentKind.MESSAGE:
            return super().save(*args, **kwargs)

        with transaction.atomic():
            # Only messages count as comments; actions ("added label bug")
            # don't.
            thread = self.thread
            thread.total_comments = models.F("total_comments") + 1
            thread.save(update_fields=["total_comments", "updated_at"])
            thread.refresh_from_db(fields=["total_comments"])

            return super().save(*args, **kwargs)
