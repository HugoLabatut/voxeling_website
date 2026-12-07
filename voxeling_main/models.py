import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone, translation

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
} | {code for code, _ in settings.LANGUAGES}

def default_languages():
    return [settings.LANGUAGE_CODE]

def media_upload_to(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"gestionara/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{extension}"

# Create your models here.
class SiteSettings(models.Model):
    validation_enabled = models.BooleanField(default=False)
    # Langues ouvertes aux visiteurs ; la langue par défaut l'est toujours
    languages = models.JSONField(default=default_languages)

    class Meta:
        verbose_name = "paramètres du site"

    def __str__(self):
        return "Paramètres du site"

    @classmethod
    def load(cls):
        site_settings, _ = cls.objects.get_or_create(pk=1)
        return site_settings

    def enabled_languages(self):
        return [
            code for code, _ in settings.LANGUAGES
            if code == settings.LANGUAGE_CODE or code in self.languages
        ]

# Préférences d'un utilisateur de Gestionara

class UserPreferences(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferences")
    language = models.CharField(max_length=10, choices=settings.LANGUAGES, default=settings.LANGUAGE_CODE)

    class Meta:
        verbose_name = "préférences d'un utilisateur"
        verbose_name_plural = "préférences des utilisateurs"

    def __str__(self):
        return f"Préférences de {self.user}"

    @classmethod
    def for_user(cls, user):
        preferences, _ = cls.objects.get_or_create(user=user)
        return preferences

# Style du site : seules des valeurs connues ou vérifiées arrivent dans la feuille de style

HEX_COLOR = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Une couleur s'écrit #RRGGBB.")

# clé : (nom affiché, famille et graisses pour Google Fonts, famille de secours)
SITE_FONTS = {
    "source-sans-3": ("Source Sans 3", "Source+Sans+3:ital,wght@0,200..900;1,200..900", "sans-serif"),
    "inter": ("Inter", "Inter:wght@100..900", "sans-serif"),
    "lato": ("Lato", "Lato:wght@400;700", "sans-serif"),
    "montserrat": ("Montserrat", "Montserrat:wght@100..900", "sans-serif"),
    "nunito": ("Nunito", "Nunito:wght@200..1000", "sans-serif"),
    "open-sans": ("Open Sans", "Open+Sans:wght@300..800", "sans-serif"),
    "poppins": ("Poppins", "Poppins:wght@400;500;600;700", "sans-serif"),
    "raleway": ("Raleway", "Raleway:wght@100..900", "sans-serif"),
    "lora": ("Lora", "Lora:wght@400..700", "serif"),
    "merriweather": ("Merriweather", "Merriweather:wght@400;700", "serif"),
    "playfair-display": ("Playfair Display", "Playfair+Display:wght@400..900", "serif"),
}

CORNER_RADII = {"square": 0, "soft": 10, "round": 25}

def font_stack(key):
    name, _, fallback = SITE_FONTS.get(key, SITE_FONTS["source-sans-3"])
    return f"'{name}', system-ui, {fallback}"

def readable_text_on(color):
    # Noir ou blanc, selon ce qui se lit le mieux sur la couleur donnée (WCAG)
    channels = []
    for index in (1, 3, 5):
        value = int(color[index:index + 2], 16) / 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    luminance = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    return "#000000" if luminance > 0.179 else "#ffffff"

class SiteStyle(models.Model):
    class Corners(models.TextChoices):
        SQUARE = "square", "Carrés"
        SOFT = "soft", "Légèrement arrondis"
        ROUND = "round", "Arrondis"

    FONT_CHOICES = [(key, font[0]) for key, font in SITE_FONTS.items()]

    site_name = models.CharField(max_length=60, default="Voxeling")
    logo = models.ForeignKey(
        "Media",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+"
    )
    primary_color = models.CharField(max_length=7, default="#1371FF", validators=[HEX_COLOR])
    background_color = models.CharField(max_length=7, default="#000000", validators=[HEX_COLOR])
    text_color = models.CharField(max_length=7, default="#ffffff", validators=[HEX_COLOR])
    body_font = models.CharField(max_length=30, choices=FONT_CHOICES, default="source-sans-3")
    heading_font = models.CharField(max_length=30, choices=FONT_CHOICES, default="source-sans-3")
    corners = models.CharField(max_length=10, choices=Corners.choices, default=Corners.ROUND)

    # En-tête et pied de page
    class BarShape(models.TextChoices):
        ROUNDED = "rounded", "Arrondie"
        STRAIGHT = "straight", "Droite"

    header_color = models.CharField(max_length=7, blank=True, validators=[HEX_COLOR])
    header_shape = models.CharField(max_length=10, choices=BarShape.choices, default=BarShape.ROUNDED)
    header_sticky = models.BooleanField(default=False)
    footer_color = models.CharField(max_length=7, default="#212529", validators=[HEX_COLOR])
    footer_shape = models.CharField(max_length=10, choices=BarShape.choices, default=BarShape.ROUNDED)
    footer_text = models.CharField(max_length=200, default="© 2026 Hugo LABATUT (EI)", blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)

    class Meta:
        verbose_name = "style du site"

    def __str__(self):
        return "Style du site"

    @classmethod
    def load(cls):
        site_style, _ = cls.objects.get_or_create(pk=1)
        return site_style

    def safe_color(self, field):
        value = getattr(self, field)
        try:
            HEX_COLOR(value)
        except ValidationError:
            return self._meta.get_field(field).default
        return value

    def font_url(self):
        families = sorted({SITE_FONTS.get(key, SITE_FONTS["source-sans-3"])[1] for key in (self.body_font, self.heading_font)})
        return "https://fonts.googleapis.com/css2?" + "&".join(f"family={family}" for family in families) + "&display=swap"

    def header_background(self):
        # Sans couleur propre, l'en-tête prend la couleur principale
        return (self.header_color and self.safe_color("header_color")) or self.safe_color("primary_color")

    def social_links(self):
        links = [
            ("Facebook", "facebook", self.facebook_url),
            ("Instagram", "instagram", self.instagram_url),
            ("LinkedIn", "linkedin", self.linkedin_url),
        ]
        return [{"name": name, "icon": icon, "url": url} for name, icon, url in links if url.startswith("https://")]

    def css_variables(self):
        primary = self.safe_color("primary_color")
        header = self.header_background()
        footer = self.safe_color("footer_color")
        return {
            "--voxeling-ink": primary,
            "--voxeling-on-ink": readable_text_on(primary),
            "--voxeling-accent": self.safe_color("text_color"),
            "--voxeling-background": self.safe_color("background_color"),
            "--site-font": font_stack(self.body_font),
            "--site-heading-font": font_stack(self.heading_font),
            "--site-radius": f"{CORNER_RADII.get(self.corners, 25)}px",
            "--site-header": header,
            "--site-on-header": readable_text_on(header),
            "--site-footer": footer,
            "--site-on-footer": readable_text_on(footer),
        }

    def ink_theme(self):
        # Thème Bootstrap de l'en-tête : texte clair sur une couleur foncée
        return "dark" if readable_text_on(self.header_background()) == "#ffffff" else "light"

    def footer_theme(self):
        return "dark" if readable_text_on(self.safe_color("footer_color")) == "#ffffff" else "light"

    def css(self):
        return ":root{" + "".join(f"{name}:{value};" for name, value in self.css_variables().items()) + "}"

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

def document_upload_to(instance, filename):
    return f"gestionara/documents/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.pdf"

class Document(models.Model):
    file = models.FileField(upload_to=document_upload_to)
    title = models.CharField(max_length=255)
    original_name = models.CharField(max_length=255, blank=True)
    size = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_documents"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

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
    slug = models.SlugField(max_length=255)
    language = models.CharField(max_length=10, choices=settings.LANGUAGES, default=settings.LANGUAGE_CODE)
    # Page d'origine dont celle-ci est la traduction (vide pour la page d'origine)
    translation_of = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="translations"
    )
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
        constraints = [
            # Une même adresse peut servir une fois par langue : /chambres/ et /en/chambres/
            models.UniqueConstraint(fields=["slug", "language"], name="unique_page_slug_per_language")
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        with translation.override(self.language):
            return reverse("cms-page", kwargs={"slug": self.slug})

    def translation_root(self):
        return self.translation_of or self

    def translation_group(self):
        root = self.translation_root()
        return Page.objects.filter(models.Q(pk=root.pk) | models.Q(translation_of=root))

    def delete(self, *args, **kwargs):
        # Les traductions restent liées entre elles : la plus ancienne devient la page d'origine
        translations = list(self.translations.order_by("id"))
        if translations:
            new_root = translations[0]
            Page.objects.filter(pk__in=[page.pk for page in translations[1:]]).update(translation_of=new_root)
            Page.objects.filter(pk=new_root.pk).update(translation_of=None)
        return super().delete(*args, **kwargs)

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
    language = models.CharField(max_length=10, choices=settings.LANGUAGES, default=settings.LANGUAGE_CODE)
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

# Statistiques : aucune donnée qui permette de suivre une personne d'un jour à l'autre

class VisitSalt(models.Model):
    day = models.DateField(unique=True)
    value = models.CharField(max_length=64)

    def __str__(self):
        return f"Sel du {self.day}"

class PageView(models.Model):
    class Source(models.TextChoices):
        DIRECT = "direct", "Accès direct"
        SEARCH = "search", "Moteurs de recherche"
        SOCIAL = "social", "Réseaux sociaux"
        WEBSITE = "website", "Autres sites"
        INTERNAL = "internal", "Navigation sur le site"

    class Device(models.TextChoices):
        DESKTOP = "desktop", "Ordinateur"
        MOBILE = "mobile", "Mobile"
        TABLET = "tablet", "Tablette"

    day = models.DateField(db_index=True)
    path = models.CharField(max_length=255)
    # Empreinte de l'IP et du navigateur, salée avec un sel qui change chaque jour
    visitor = models.CharField(max_length=64)
    source = models.CharField(max_length=20, choices=Source.choices)
    referrer_host = models.CharField(max_length=255, blank=True)
    device = models.CharField(max_length=20, choices=Device.choices)

    def __str__(self):
        return f"{self.day} {self.path}"

class ContactSubmission(models.Model):
    day = models.DateField(db_index=True)

    def __str__(self):
        return f"Message du {self.day}"

# Ce qui reste des visites une fois les données brutes supprimées (après 13 mois)
class DailyStat(models.Model):
    day = models.DateField(unique=True)
    views = models.PositiveIntegerField(default=0)
    visits = models.PositiveIntegerField(default=0)
    contacts = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["day"]

    def __str__(self):
        return f"Statistiques du {self.day}"
