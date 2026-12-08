from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.contrib.auth.models import Group
from rest_framework.validators import UniqueValidator
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
import re
from .models import Page, Media, Document, MenuItem, SiteIdentity, SiteSettings, SiteStyle, UserPreferences, SITE_FONTS, RESERVED_SLUGS
from .blocks import clean_blocks, is_safe_url, BlockError

MEDIA_ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP", "GIF")

User = get_user_model()

def unique_email_field():
    return serializers.EmailField(
        required=True,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                lookup="iexact",
                message="Cette adresse e-mail est déjà utilisée."
            )
        ]
    )

class UserUpdateSerializer(serializers.ModelSerializer):
    email = unique_email_field()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_staff",
            "is_active",
            "date_joined"
        )
        read_only_fields = ("id", "date_joined")

class ManagedUserSerializer(serializers.ModelSerializer):
    groups = serializers.StringRelatedField(
        many=True,
        read_only=True
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_staff",
            "is_active",
            "date_joined",
            "groups"
        )

class UserCreateSerializer(serializers.ModelSerializer):
    email = unique_email_field()

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        employee_group, _ = Group.objects.get_or_create(name="Employee")
        user.groups.add(employee_group)
        return user

class ProfileSerializer(serializers.ModelSerializer):
    email = unique_email_field()

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
        read_only_fields = ("username",)

class PreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPreferences
        fields = ("language",)

class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)

    # Messages sans nom de champ : ils s'affichent tels quels dans Gestionara
    def validate(self, data):
        user = self.context["user"]
        if not user.check_password(data["old_password"]):
            raise serializers.ValidationError("Le mot de passe actuel est incorrect.")
        try:
            validate_password(data["new_password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(list(error.messages))
        return data

# CMS

class PageListSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    is_live = serializers.BooleanField(read_only=True)

    class Meta:
        model = Page
        fields = (
            "id",
            "title",
            "slug",
            "language",
            "translation_of",
            "status",
            "author",
            "is_live",
            "published_at",
            "updated_at"
        )

    def get_author(self, page):
        if page.author is None:
            return None
        return page.author.get_full_name().strip() or page.author.get_username()

CUSTOM_CODE_MAX_LENGTH = 50_000

class PageSerializer(PageListSerializer):
    class Meta:
        model = Page
        fields = PageListSerializer.Meta.fields + (
            "content",
            "seo_title",
            "seo_description",
            "noindex",
            "custom_css",
            "custom_js",
            "created_at"
        )
        read_only_fields = ("translation_of", "status", "published_at", "created_at", "updated_at")
        # Adresse unique par langue : vérifiée dans validate(), avec un message clair
        validators = []

    def validate_slug(self, slug):
        # Les modules installés ont leurs pages publiques sous /<nom>/
        if slug in RESERVED_SLUGS or slug in settings.GESTIONARA_MODULES:
            raise serializers.ValidationError("Cette adresse est réservée par le site.")
        return slug

    def validate_language(self, language):
        # Changer la langue d'une page mélangerait ses traductions : on traduit plutôt la page
        if self.instance and language != self.instance.language:
            raise serializers.ValidationError("La langue d'une page ne change pas : traduisez-la plutôt.")
        return language

    def validate(self, data):
        slug = data.get("slug", getattr(self.instance, "slug", None))
        language = data.get("language", getattr(self.instance, "language", settings.LANGUAGE_CODE))
        pages = Page.objects.filter(slug=slug, language=language)
        if self.instance:
            pages = pages.exclude(pk=self.instance.pk)
        if pages.exists():
            raise serializers.ValidationError({"slug": "Une autre page utilise déjà cette adresse dans cette langue."})
        return data

    def validate_content(self, content):
        try:
            return clean_blocks(content)
        except BlockError as error:
            raise serializers.ValidationError(str(error))

    def validate_custom_css(self, code):
        return self.clean_custom_code("custom_css", code, "</style")

    def validate_custom_js(self, code):
        return self.clean_custom_code("custom_js", code, "</script")

    def clean_custom_code(self, field, code, closing_tag):
        # Le JavaScript d'une page s'exécute chez chaque visiteur, et dans la prévisualisation
        # avec la session de qui l'ouvre : seul un administrateur l'écrit
        code = code.strip()
        current = getattr(self.instance, field, "")
        request = self.context.get("request")
        if code != current and not (request and request.user.is_staff):
            raise serializers.ValidationError("Seul un administrateur modifie le code personnalisé d'une page.")
        if len(code) > CUSTOM_CODE_MAX_LENGTH:
            raise serializers.ValidationError(f"Le code dépasse {CUSTOM_CODE_MAX_LENGTH} caractères.")
        # Le code est inséré tel quel dans <style> ou <script> : il ne doit pas pouvoir en sortir
        if closing_tag in code.lower() or "<!--" in code:
            raise serializers.ValidationError(f"Le code ne peut pas contenir « {closing_tag}> » ni « <!-- ».")
        return code

class PageStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Page.Status.choices)
    published_at = serializers.DateTimeField(required=False, allow_null=True)

class MediaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Media
        fields = (
            "id",
            "file",
            "url",
            "alt",
            "original_name",
            "width",
            "height",
            "size",
            "created_at"
        )
        read_only_fields = ("original_name", "width", "height", "size", "created_at")
        extra_kwargs = {"file": {"write_only": True}}

    def get_url(self, media):
        return media.file.url

    def validate_file(self, file):
        if self.instance is not None:
            raise serializers.ValidationError("Le fichier d'un média ne peut pas être remplacé.")
        if file.size > settings.GESTIONARA_MEDIA_MAX_SIZE:
            raise serializers.ValidationError("L'image dépasse 5 Mo.")
        if file.image.format not in MEDIA_ALLOWED_FORMATS:
            raise serializers.ValidationError("Formats acceptés : JPEG, PNG, WebP, GIF.")
        return file

    def validate_alt(self, alt):
        alt = alt.strip()
        if not alt:
            raise serializers.ValidationError("Le texte alternatif est obligatoire.")
        return alt

    def create(self, validated_data):
        file = validated_data["file"]
        validated_data["original_name"] = file.name[:255]
        validated_data["size"] = file.size
        return super().create(validated_data)

class DocumentSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "file",
            "url",
            "title",
            "original_name",
            "size",
            "created_at"
        )
        read_only_fields = ("original_name", "size", "created_at")
        extra_kwargs = {"file": {"write_only": True}}

    def get_url(self, document):
        return document.file.url

    def validate_file(self, file):
        if self.instance is not None:
            raise serializers.ValidationError("Le fichier d'un document ne peut pas être remplacé.")
        if file.size > settings.GESTIONARA_DOCUMENT_MAX_SIZE:
            raise serializers.ValidationError("Le document dépasse 10 Mo.")
        # Le nom ne suffit pas : on vérifie la signature d'un vrai PDF
        header = file.read(5)
        file.seek(0)
        if not file.name.lower().endswith(".pdf") or header != b"%PDF-":
            raise serializers.ValidationError("Seuls les fichiers PDF sont acceptés.")
        return file

    def validate_title(self, title):
        title = title.strip()
        if not title:
            raise serializers.ValidationError("Le titre du document est obligatoire.")
        return title

    def create(self, validated_data):
        file = validated_data["file"]
        validated_data["original_name"] = file.name[:255]
        validated_data["size"] = file.size
        return super().create(validated_data)

class SiteStyleSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    favicon_url = serializers.SerializerMethodField()
    font_url = serializers.CharField(read_only=True)
    variables = serializers.DictField(source="css_variables", read_only=True)
    fonts = serializers.SerializerMethodField()

    class Meta:
        model = SiteStyle
        fields = (
            "site_name",
            "logo",
            "logo_url",
            "favicon",
            "favicon_url",
            "primary_color",
            "background_color",
            "text_color",
            "body_font",
            "heading_font",
            "corners",
            "header_color",
            "header_shape",
            "header_sticky",
            "footer_color",
            "footer_shape",
            "footer_text",
            "facebook_url",
            "instagram_url",
            "linkedin_url",
            "font_url",
            "variables",
            "fonts"
        )

    def get_logo_url(self, site_style):
        return site_style.logo.file.url if site_style.logo else None

    def get_favicon_url(self, site_style):
        return site_style.favicon.file.url if site_style.favicon else None

    def get_fonts(self, site_style):
        return [{"key": key, "label": font[0]} for key, font in SITE_FONTS.items()]

    def validate_site_name(self, site_name):
        site_name = site_name.strip()
        if not site_name:
            raise serializers.ValidationError("Le nom du site est obligatoire.")
        return site_name

    def validate_footer_text(self, footer_text):
        return footer_text.strip()

    def validate(self, data):
        # Liens des réseaux sociaux : adresses https uniquement
        for field in ("facebook_url", "instagram_url", "linkedin_url"):
            if data.get(field) and not data[field].startswith("https://"):
                raise serializers.ValidationError({field: "Le lien doit commencer par https://."})

        # Couleurs enregistrées en minuscules : #1371ff et #1371FF sont la même couleur
        for field in ("primary_color", "background_color", "text_color", "header_color", "footer_color"):
            if field in data:
                data[field] = data[field].lower()
        return data

class MenuItemSerializer(serializers.ModelSerializer):
    page_title = serializers.CharField(source="page.title", read_only=True, default=None)

    class Meta:
        model = MenuItem
        fields = ("id", "location", "language", "label", "page", "page_title", "url", "order")

    def validate_url(self, url):
        url = url.strip()
        if url and not is_safe_url(url):
            raise serializers.ValidationError("Le lien doit commencer par /, http://, https://, mailto: ou tel:.")
        return url

    def validate(self, data):
        page = data.get("page", getattr(self.instance, "page", None))
        url = data.get("url", getattr(self.instance, "url", ""))
        if bool(page) == bool(url):
            raise serializers.ValidationError("Choisissez soit une page du site, soit un lien.")
        return data

class SiteSettingsSerializer(serializers.ModelSerializer):
    available_languages = serializers.SerializerMethodField()
    default_language = serializers.SerializerMethodField()

    class Meta:
        model = SiteSettings
        fields = ("validation_enabled", "languages", "available_languages", "default_language")

    def get_available_languages(self, site_settings):
        return [{"code": code, "name": name} for code, name in settings.LANGUAGES]

    def get_default_language(self, site_settings):
        return settings.LANGUAGE_CODE

    def validate_languages(self, languages):
        known = [code for code, _ in settings.LANGUAGES]
        if not isinstance(languages, list) or any(code not in known for code in languages):
            raise serializers.ValidationError("Langue inconnue.")
        # La langue par défaut reste ouverte : c'est elle qui sert les adresses sans préfixe
        return [code for code in known if code in languages or code == settings.LANGUAGE_CODE]

class SiteIdentitySerializer(serializers.ModelSerializer):
    home_page_title = serializers.CharField(source="home_page.title", read_only=True, default=None)
    missing_legal_fields = serializers.ListField(read_only=True)

    class Meta:
        model = SiteIdentity
        fields = (
            "company_name",
            "legal_form",
            "address",
            "email",
            "phone",
            "siren",
            "registration",
            "naf_code",
            "vat_number",
            "vat_exempt",
            "publisher",
            "host_name",
            "host_address",
            "host_phone",
            "host_url",
            "description",
            "home_page",
            "home_page_title",
            "missing_legal_fields",
        )

    def to_internal_value(self, data):
        # Espaces superflus retirés de tous les textes
        data = {key: value.strip() if isinstance(value, str) else value for key, value in data.items()}
        return super().to_internal_value(data)

    def validate_siren(self, siren):
        siren = re.sub(r"\s+", "", siren)
        if siren and not re.fullmatch(r"\d{9}|\d{14}", siren):
            raise serializers.ValidationError("Le SIREN compte 9 chiffres (14 pour un SIRET).")
        return siren

    def validate_vat_number(self, vat_number):
        vat_number = re.sub(r"\s+", "", vat_number).upper()
        if vat_number and not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{2,13}", vat_number):
            raise serializers.ValidationError("Numéro de TVA invalide : il commence par le code du pays, par exemple FR.")
        return vat_number

    def validate_host_url(self, host_url):
        if host_url and not host_url.startswith("https://"):
            raise serializers.ValidationError("L'adresse du site de l'hébergeur commence par https://.")
        return host_url

    def validate_home_page(self, page):
        # L'accueil suit les traductions : on garde la page d'origine
        return page.translation_root() if page else None
