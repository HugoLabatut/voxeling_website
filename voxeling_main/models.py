import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

# Adresses déjà utilisées par le site : une page du CMS ne peut pas les prendre
RESERVED_SLUGS = {
    "admin",
    "api",
    "contact",
    "gestionara",
    "legal",
    "media",
    "plan",
    "privacy",
    "static",
    "success",
}

def media_upload_to(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"gestionara/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{extension}"

# Create your models here.
class SiteSettings(models.Model):
    validation_enabled = models.BooleanField(default=False)

    class Meta:
        verbose_name = "paramètres du site"

    def __str__(self):
        return "Paramètres du site"

    @classmethod
    def load(cls):
        site_settings, _ = cls.objects.get_or_create(pk=1)
        return site_settings

class Media(models.Model):
    file = models.ImageField(
        upload_to=media_upload_to,
        width_field="width",
        height_field="height"
    )
    alt = models.CharField(max_length=255)
    original_name = models.CharField(max_length=255, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    size = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_media"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name or self.file.name

    def delete(self, *args, **kwargs):
        storage, name = self.file.storage, self.file.name
        super().delete(*args, **kwargs)
        storage.delete(name)

class Page(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        REVIEW = "review", "En relecture"
        SCHEDULED = "scheduled", "Programmée"
        PUBLISHED = "published", "Publiée"
        ARCHIVED = "archived", "Archivée"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    content = models.JSONField(default=list, blank=True)
    seo_title = models.CharField(max_length=255, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    noindex = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pages"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("cms-page", kwargs={"slug": self.slug})

    def is_live(self):
        if self.status == self.Status.PUBLISHED:
            return True
        return (
            self.status == self.Status.SCHEDULED
            and self.published_at is not None
            and self.published_at <= timezone.now()
        )

class MenuItem(models.Model):
    class Location(models.TextChoices):
        HEADER = "header", "En-tête"
        FOOTER = "footer", "Pied de page"

    location = models.CharField(max_length=20, choices=Location.choices)
    label = models.CharField(max_length=100)
    page = models.ForeignKey(
        Page,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="menu_items"
    )
    url = models.CharField(max_length=500, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["location", "order", "id"]

    def __str__(self):
        return self.label

    def get_url(self):
        if self.page:
            return self.page.get_absolute_url()
        return self.url
