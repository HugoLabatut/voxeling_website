from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.contrib.auth.models import Group
from rest_framework.validators import UniqueValidator
from django.conf import settings
from .models import Page, Media, MenuItem, SiteSettings, RESERVED_SLUGS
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

class PageSerializer(PageListSerializer):
    class Meta:
        model = Page
        fields = PageListSerializer.Meta.fields + (
            "content",
            "seo_title",
            "seo_description",
            "noindex",
            "created_at"
        )
        read_only_fields = ("status", "published_at", "created_at", "updated_at")

    def validate_slug(self, slug):
        if slug in RESERVED_SLUGS:
            raise serializers.ValidationError("Cette adresse est réservée par le site.")
        return slug

    def validate_content(self, content):
        try:
            return clean_blocks(content)
        except BlockError as error:
            raise serializers.ValidationError(str(error))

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

class MenuItemSerializer(serializers.ModelSerializer):
    page_title = serializers.CharField(source="page.title", read_only=True, default=None)

    class Meta:
        model = MenuItem
        fields = ("id", "location", "label", "page", "page_title", "url", "order")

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
    class Meta:
        model = SiteSettings
        fields = ("validation_enabled",)
