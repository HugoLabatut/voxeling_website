from django.db import models

# Create your models here.
class Page(models.Model):
    title = models.CharField(max_length=255)
    slug = models.CharField(max_length=255)
    status = models.BooleanField()
    content = models.JSONField(default=list, blank=True)
    created_at = models.DateField()
    updated_at = models.DateField()
