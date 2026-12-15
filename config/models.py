from django.db import models


class TimeGmtModels(models.Model):
    gmt_created = models.DateTimeField(auto_now_add=True)
    gmt_modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
