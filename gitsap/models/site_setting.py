from django.db import models


class SiteSetting(models.Model):
    key = models.CharField(max_length=128, primary_key=True)
    value = models.JSONField()

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "site_settings"
