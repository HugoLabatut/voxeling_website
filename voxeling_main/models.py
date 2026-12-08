import uuid
from decimal import Decimal, ROUND_HALF_UP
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

    site_name = models.CharField(max_length=60, default="Mon site")
    logo = models.ForeignKey(
        "Media",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+"
    )
    # Icône de l'onglet du navigateur ; sans elle, le logo
    favicon = models.ForeignKey(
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
    footer_text = models.CharField(max_length=200, default="", blank=True)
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

    def favicon_url(self):
        icon = self.favicon or self.logo
        return icon.file.url if icon else ""

# Identité de l'éditeur du site : mentions légales, confidentialité, balises meta (une seule ligne)

class SiteIdentity(models.Model):
    company_name = models.CharField(max_length=200, blank=True)
    legal_form = models.CharField(max_length=60, blank=True)
    address = models.CharField(max_length=300, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    siren = models.CharField(max_length=14, blank=True)
    # Immatriculation (RCS, RM...) et capital, pour une société
    registration = models.CharField(max_length=200, blank=True)
    naf_code = models.CharField(max_length=10, blank=True)
    vat_number = models.CharField(max_length=20, blank=True)
    # Franchise en base de TVA : mention « TVA non applicable, art. 293 B du CGI »
    vat_exempt = models.BooleanField(default=False)
    publisher = models.CharField(max_length=120, blank=True)

    host_name = models.CharField(max_length=120, blank=True)
    host_address = models.CharField(max_length=300, blank=True)
    host_phone = models.CharField(max_length=120, blank=True)
    host_url = models.URLField(blank=True)

    # Description courte du site, pour les moteurs de recherche et les partages
    description = models.CharField(max_length=300, blank=True)
    # Page du CMS affichée à l'accueil ; sans elle, un accueil simple
    home_page = models.ForeignKey(
        "Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+"
    )

    class Meta:
        verbose_name = "identité du site"

    def __str__(self):
        return "Identité du site"

    @classmethod
    def load(cls):
        identity, _ = cls.objects.get_or_create(pk=1)
        return identity

    def missing_legal_fields(self):
        # Mentions obligatoires (loi pour la confiance dans l'économie numérique, art. 6)
        required = {
            "company_name": "nom ou raison sociale",
            "address": "adresse",
            "email": "e-mail",
            "publisher": "directeur de la publication",
            "host_name": "hébergeur",
            "host_address": "adresse de l'hébergeur",
            "host_phone": "téléphone de l'hébergeur",
        }
        return [label for field, label in required.items() if not getattr(self, field).strip()]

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
    # Code ajouté à la page publiée ; seuls les administrateurs le modifient
    custom_css = models.TextField(blank=True)
    custom_js = models.TextField(blank=True)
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

# Modules : leur code est dans modules/<nom>/, leur état ici

class InstalledModule(models.Model):
    name = models.CharField(max_length=40, unique=True)
    version = models.CharField(max_length=20)
    # Un module installé reste invisible tant qu'un administrateur ne l'a pas activé
    enabled = models.BooleanField(default=False)
    installed_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "module installé"
        verbose_name_plural = "modules installés"

    def __str__(self):
        return self.name

class ModuleTaskRun(models.Model):
    module = models.CharField(max_length=40)
    task = models.CharField(max_length=60)
    last_run = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["module", "task"], name="unique_module_task")]

    def __str__(self):
        return f"{self.module}.{self.task}"

# Facturation électronique : Gestionara prépare les factures, une plateforme agréée (PA) les émet

VAT_RATES = ("0", "2.1", "5.5", "10", "20")

class InvoicingSettings(models.Model):
    # Plateforme agréée qui émet les factures (voir invoicing/connectors)
    connector = models.CharField(max_length=20, blank=True)
    # Compte qui reçoit les paiements, imprimé sur les factures (saisi par un administrateur)
    iban = models.CharField(max_length=34, blank=True)
    # Franchise en base de TVA (art. 293 B du CGI) : factures sans TVA, avec la mention légale
    vat_exempt = models.BooleanField(default=False)
    default_due_days = models.PositiveSmallIntegerField(default=30)
    terms = models.TextField(
        max_length=525,
        blank=True,
        default="Pénalités de retard : trois fois le taux d'intérêt légal. "
                "Indemnité forfaitaire pour frais de recouvrement : 40 €. Pas d'escompte pour paiement anticipé."
    )

    class Meta:
        verbose_name = "paramètres de facturation"

    def __str__(self):
        return "Paramètres de facturation"

    @classmethod
    def load(cls):
        invoicing_settings, _ = cls.objects.get_or_create(pk=1)
        return invoicing_settings

class PlatformConnection(models.Model):
    connector = models.CharField(max_length=20, unique=True)
    # Jetons chiffrés avec GESTIONARA_ENCRYPTION_KEY : jamais lisibles en clair dans la base
    access_token = models.TextField()
    refresh_token = models.TextField(blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    account_name = models.CharField(max_length=255, blank=True)
    # Données utiles de la plateforme, sans secret
    account_data = models.JSONField(default=dict, blank=True)
    connected_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    connected_at = models.DateTimeField(auto_now_add=True)
    last_error = models.TextField(blank=True)

    def __str__(self):
        return self.connector

siren_validator = RegexValidator(r"^(\d{9}|\d{14})$", "Le SIREN compte 9 chiffres (14 pour un SIRET).")
vat_number_validator = RegexValidator(r"^[A-Z]{2}[0-9A-Z]{2,13}$", "Numéro de TVA invalide (exemple : FR12345678901).")

class InvoiceCustomer(models.Model):
    class Kind(models.TextChoices):
        COMPANY = "company", "Entreprise"
        INDIVIDUAL = "individual", "Particulier"

    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.COMPANY)
    name = models.CharField(max_length=250, blank=True)
    first_name = models.CharField(max_length=60, blank=True)
    last_name = models.CharField(max_length=60, blank=True)
    email = models.EmailField(blank=True)
    siren = models.CharField(max_length=14, blank=True, validators=[siren_validator])
    vat_number = models.CharField(max_length=20, blank=True, validators=[vat_number_validator])
    street_address = models.CharField(max_length=250)
    zip_code = models.CharField(max_length=20)
    city = models.CharField(max_length=50)
    country_code = models.CharField(max_length=2, default="FR")
    # Identifiant du client sur chaque plateforme : {"qonto": "uuid"}
    remote_ids = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "last_name", "first_name"]
        verbose_name = "client facturé"
        verbose_name_plural = "clients facturés"

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        if self.kind == self.Kind.COMPANY:
            return self.name
        return f"{self.first_name} {self.last_name}".strip()

class Invoice(models.Model):
    class Kind(models.TextChoices):
        INVOICE = "invoice", "Facture"
        CREDIT_NOTE = "credit_note", "Avoir"

    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        ISSUED = "issued", "Émise"
        PAID = "paid", "Payée"
        CANCELED = "canceled", "Annulée"

    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.INVOICE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    # Une facture émise ne se supprime pas : elle est archivée 10 ans (art. L123-22 du Code de commerce)
    customer = models.ForeignKey(InvoiceCustomer, on_delete=models.PROTECT, related_name="invoices")
    credited_invoice = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="credit_notes")
    reason = models.CharField(max_length=500, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    # Numéro attribué par la plateforme à l'émission
    number = models.CharField(max_length=40, blank=True)
    connector = models.CharField(max_length=20, blank=True)
    remote_id = models.CharField(max_length=64, blank=True)
    attachment_id = models.CharField(max_length=64, blank=True)
    public_url = models.URLField(max_length=500, blank=True)
    # Envoyée sur le réseau de facturation électronique (sinon : facture émise sans transmission, par exemple à un particulier)
    einvoice_sent = models.BooleanField(default=False)
    # Cycle de vie renvoyé par la plateforme : [{"code": 200, "date": "...", "reason": "..."}]
    lifecycle = models.JSONField(default=list, blank=True)
    sync_error = models.TextField(blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    # Facture créée par un module (réservation, vente...) : le module la retrouve avec source_ref
    source_module = models.CharField(max_length=40, blank=True)
    source_ref = models.CharField(max_length=100, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "facture"
        permissions = [("manage_invoices", "Gérer les factures")]

    def __str__(self):
        return self.number or f"{self.get_kind_display()} n° provisoire {self.pk}"

    def totals(self):
        total_ht = sum((line.total_ht() for line in self.lines.all()), Decimal("0"))
        total_vat = sum((line.total_vat() for line in self.lines.all()), Decimal("0"))
        return {"total_ht": total_ht, "total_vat": total_vat, "total_ttc": total_ht + total_vat}

    @property
    def last_event_code(self):
        return self.lifecycle[-1]["code"] if self.lifecycle else None

class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    position = models.PositiveSmallIntegerField(default=0)
    title = models.CharField(max_length=40)
    description = models.CharField(max_length=300, blank=True)
    # Négative dans un avoir
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit = models.CharField(max_length=20, blank=True)
    # Prix unitaire hors taxes
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    vat_rate = models.DecimalField(max_digits=4, decimal_places=1, choices=[(Decimal(rate), f"{rate} %") for rate in VAT_RATES])

    class Meta:
        ordering = ["position", "pk"]

    def __str__(self):
        return self.title

    def total_ht(self):
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def total_vat(self):
        return (self.total_ht() * self.vat_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

class ReceivedInvoice(models.Model):
    connector = models.CharField(max_length=20)
    remote_id = models.CharField(max_length=64)
    supplier_name = models.CharField(max_length=255, blank=True)
    supplier_vat_number = models.CharField(max_length=20, blank=True)
    number = models.CharField(max_length=100, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="EUR")
    issue_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, blank=True)
    is_einvoice = models.BooleanField(default=False)
    attachment_id = models.CharField(max_length=64, blank=True)
    fetched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issue_date", "-pk"]
        verbose_name = "facture reçue"
        verbose_name_plural = "factures reçues"
        constraints = [models.UniqueConstraint(fields=["connector", "remote_id"], name="unique_received_invoice")]

    def __str__(self):
        return f"{self.supplier_name} {self.number}".strip()
