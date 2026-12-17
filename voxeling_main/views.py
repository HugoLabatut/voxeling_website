"""
-> Gestionara - views.py
-> API, public site and back office views
-> Copyright (c) Voxeling. All rights reserved.
"""

import base64

from django.shortcuts import render, redirect
from .forms import ClientContactForm
from django.conf import settings
from django.core.mail import EmailMessage
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAdminUser
from .serializers import UserUpdateSerializer, ProfileSerializer, PasswordChangeSerializer
from .serializers import ManagedUserSerializer, UserCreateSerializer
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.urls import reverse
from rest_framework import status
from django.db import transaction
from smtplib import SMTPException
from django.contrib.auth import views as auth_views
from django.http import Http404
from django.utils import translation
from django.utils.translation import gettext as _
from django.templatetags.static import static
from .models import Page, Media, Document, MenuItem, SiteIdentity, SiteSettings, SiteStyle, UserPreferences
from .serializers import PageListSerializer, PageSerializer, PageStatusSerializer
from .serializers import MediaSerializer, MenuItemSerializer, SiteSettingsSerializer
from .serializers import DocumentSerializer, SiteStyleSerializer, PreferencesSerializer, SiteIdentitySerializer
from .languages import LANGUAGE_NAMES
from .modules.permissions import has_module_permission
from .modules.registry import module_configs
from .models import InstalledModule
from django.contrib.auth.models import Group, Permission
from .blocks import blocks_for_display
from . import workflow
from . import analytics
from . import security
from .invoicing.views import can_invoice

class GestionaraLoginView(auth_views.LoginView):
    template_name = "gestionara/login.html"

    def post(self, request, *args, **kwargs):
        # Failures are counted by security.ThrottledModelBackend, for every login form
        if security.login_locked(request, request.POST.get("username", "")):
            return self.render_to_response(
                self.get_context_data(
                    form=self.get_form_class()(request),
                    lockout_error="Trop de tentatives de connexion. Réessayez dans 15 minutes."
                ),
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        return super().post(request, *args, **kwargs)

class GestionaraPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (
            user.is_staff or user.groups.filter(name="Employee").exists()
        )

@api_view(["GET", "PATCH"])
@permission_classes([GestionaraPermission])
def current_user(request):
    preferences = UserPreferences.for_user(request.user)

    if request.method == "PATCH":
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        preferences_serializer = PreferencesSerializer(preferences, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        preferences_serializer.is_valid(raise_exception=True)
        serializer.save()
        preferences_serializer.save()

    site_settings = SiteSettings.load()
    return Response({
        **ProfileSerializer(request.user).data,
        **PreferencesSerializer(preferences).data,
        "name": request.user.first_name.strip() or request.user.get_username(),
        "is_staff": request.user.is_staff,
        "can_publish": workflow.can_publish(request.user, site_settings),
        "can_review": workflow.can_review(request.user, site_settings),
        "validation_enabled": site_settings.validation_enabled,
        "can_invoice": can_invoice(request.user)
    })

@api_view(["POST"])
@permission_classes([GestionaraPermission])
def change_password(request):
    serializer = PasswordChangeSerializer(data=request.data, context={"user": request.user})
    serializer.is_valid(raise_exception=True)
    request.user.set_password(serializer.validated_data["new_password"])
    request.user.save(update_fields=["password"])
    # Keeps this session; the user's other sessions are closed
    update_session_auth_hash(request, request.user)
    return Response(status=status.HTTP_204_NO_CONTENT)

@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def users(request):
    if request.method == "POST":
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # The user is only kept if the password e-mail was sent
        try:
            with transaction.atomic():
                user = serializer.save()

                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                link = request.build_absolute_uri(
                    reverse(
                        "gestionara-set-password",
                        kwargs={"uidb64": uid, "token": token},
                    )
                )

                send_mail(
                    "Définir votre mot de passe Gestionara",
                    f"Bonjour {user.username}, définissez votre mot de passe avec le lien suivant : {link}",
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
        except (SMTPException, OSError):
            return Response(
                {"detail": "L'e-mail de définition du mot de passe n'a pas pu être envoyé. L'utilisateur n'a pas été créé."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(
            ManagedUserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

    if not request.user.is_staff:
        return Response(
            {"detail": "Réservé aux administrateurs"},
            status=403
        )

    queryset = (
        get_user_model()
        .objects
        .prefetch_related("groups")
        .order_by("id")
    )

    serializer = ManagedUserSerializer(queryset, many=True)
    return Response(serializer.data)

@api_view(["PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def update_user(request, user_id):
    user = get_object_or_404(get_user_model(), pk=user_id)

    if request.method == "DELETE":
        if user.pk == request.user.pk:
            return Response(
                {"detail": "Vous ne pouvez pas supprimer votre propre compte utilisateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_superuser and not request.user.is_superuser:
            return Response(
                {"detail": "Seul un superuser peut supprimer ce compte."},
                status=status.HTTP_403_FORBIDDEN
            )

        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if user.is_superuser and not request.user.is_superuser:
        return Response(
            {"detail": "Seul un superuser peut modifier ce compte."},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = UserUpdateSerializer(user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)

    new_is_staff = serializer.validated_data.get("is_staff", user.is_staff)
    new_is_active = serializer.validated_data.get("is_active", user.is_active)

    if user.pk == request.user.pk and not (new_is_staff and new_is_active):
        return Response(
            {"detail": "Vous ne pouvez pas retirer votre statut STAFF ni désactiver votre propre compte."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if new_is_staff != user.is_staff and not request.user.is_superuser:
        return Response(
            {"detail": "Seul un superuser peut modifier le statut STAFF."},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer.save()
    return Response(serializer.data)

def forbidden(detail):
    return Response({"detail": detail}, status=status.HTTP_403_FORBIDDEN)

@api_view(["GET", "POST"])
@permission_classes([GestionaraPermission])
def pages(request):
    if request.method == "POST":
        serializer = PageSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        page = serializer.save(author=request.user)
        return Response(PageSerializer(page).data, status=status.HTTP_201_CREATED)

    queryset = Page.objects.select_related("author")
    return Response(PageListSerializer(queryset, many=True).data)

@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([GestionaraPermission])
def page_detail(request, page_id):
    page = get_object_or_404(Page.objects.select_related("author"), pk=page_id)

    if request.method == "GET":
        return Response(PageSerializer(page).data)

    if not workflow.can_edit(request.user, page):
        return forbidden("Cette page est en ligne : seul un publieur peut la modifier ou la supprimer.")

    if request.method == "DELETE":
        page.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = PageSerializer(page, data=request.data, partial=True, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

@api_view(["POST"])
@permission_classes([GestionaraPermission])
def page_status(request, page_id):
    page = get_object_or_404(Page, pk=page_id)
    serializer = PageStatusSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    target = serializer.validated_data["status"]
    published_at = serializer.validated_data.get("published_at")

    error = workflow.transition_error(page, target, request.user, published_at)
    if error:
        return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)

    workflow.apply_transition(page, target, published_at)
    return Response(PageSerializer(page).data)

@api_view(["POST"])
@permission_classes([GestionaraPermission])
def page_translate(request, page_id):
    page = get_object_or_404(Page, pk=page_id)
    language = request.data.get("language")

    if language not in LANGUAGE_NAMES or language == page.language:
        return Response({"detail": "Choisissez une autre langue que celle de la page."}, status=status.HTTP_400_BAD_REQUEST)
    if page.translation_group().filter(language=language).exists():
        return Response({"detail": "Cette page est déjà traduite dans cette langue."}, status=status.HTTP_400_BAD_REQUEST)
    if Page.objects.filter(slug=page.slug, language=language).exists():
        return Response({"detail": f"Une autre page utilise déjà l'adresse /{language}/{page.slug}/."}, status=status.HTTP_400_BAD_REQUEST)

    # A translation starts as a draft copy, translated in the editor
    translated = Page.objects.create(
        title=page.title,
        slug=page.slug,
        language=language,
        translation_of=page.translation_root(),
        content=page.content,
        seo_title=page.seo_title,
        seo_description=page.seo_description,
        noindex=page.noindex,
        custom_css=page.custom_css,
        custom_js=page.custom_js,
        author=request.user
    )
    return Response(PageSerializer(translated).data, status=status.HTTP_201_CREATED)

def module_front(config):
    # The version in the URL makes browsers fetch an updated module
    assets = config.front_assets
    if assets is None:
        return None
    version = config.manifest["version"]
    return {kind: f"{static(path)}?v={version}" if path else None for kind, path in assets.items()}

MODULE_ROLE_GROUPS = ("Employee", "Reviewer", "Publisher")

def module_data(config, installed, user):
    manifest = config.manifest
    data = {
        "name": manifest["name"],
        "label": manifest["label"],
        "description": manifest["description"],
        "version": manifest["version"],
        "author": manifest["author"],
        "dependencies": manifest["dependencies"],
        "enabled": installed.enabled,
        "granted": [
            permission["codename"] for permission in manifest["permissions"]
            if has_module_permission(user, manifest["name"], permission["codename"])
        ],
        "front": module_front(config),
    }
    if user.is_staff:
        groups = {
            permission.codename: sorted(permission.group_set.filter(name__in=MODULE_ROLE_GROUPS).values_list("name", flat=True))
            for permission in Permission.objects.filter(content_type__app_label=manifest["name"], content_type__model="module")
        }
        data["permissions"] = [
            {"codename": permission["codename"], "label": permission["label"], "groups": groups.get(permission["codename"], [])}
            for permission in manifest["permissions"]
        ]
    return data

def installed_configs():
    # Modules loaded and registered (after migrate)
    installed = {module.name: module for module in InstalledModule.objects.all()}
    return [(config, installed[config.module_name]) for config in module_configs() if config.manifest and config.module_name in installed]

@api_view(["GET"])
@permission_classes([GestionaraPermission])
def installed_modules(request):
    modules = [
        module_data(config, installed, request.user)
        for config, installed in installed_configs()
        # Employees only see enabled modules
        if installed.enabled or request.user.is_staff
    ]
    return Response(modules)

@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def installed_module_detail(request, name):
    configs = dict((config.module_name, (config, installed)) for config, installed in installed_configs())
    if name not in configs:
        raise Http404
    config, installed = configs[name]

    if "enabled" in request.data:
        enabled = request.data["enabled"]
        if not isinstance(enabled, bool):
            return Response({"detail": "« enabled » vaut true ou false."}, status=status.HTTP_400_BAD_REQUEST)
        states = {other: other_installed.enabled for other, (_, other_installed) in configs.items()}
        if enabled:
            missing = [dependency for dependency in config.manifest["dependencies"] if not states.get(dependency)]
            if missing:
                return Response({"detail": f"Activez d'abord : {', '.join(missing)}."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            dependents = [
                other for other, (other_config, _installed) in configs.items()
                if states[other] and name in other_config.manifest["dependencies"]
            ]
            if dependents:
                return Response({"detail": f"Ces modules en ont besoin : {', '.join(dependents)}."}, status=status.HTTP_400_BAD_REQUEST)
        installed.enabled = enabled
        installed.save(update_fields=["enabled", "updated_at"])

    if "permissions" in request.data:
        # {"<codename>": ["Employee", ...]}: roles granted each permission
        roles = request.data["permissions"]
        codenames = {permission["codename"] for permission in config.manifest["permissions"]}
        if not isinstance(roles, dict) or any(
            codename not in codenames or not isinstance(groups, list) or any(group not in MODULE_ROLE_GROUPS for group in groups)
            for codename, groups in roles.items()
        ):
            return Response({"detail": "Permissions ou rôles inconnus."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            for codename, groups in roles.items():
                permission = Permission.objects.get(content_type__app_label=name, content_type__model="module", codename=codename)
                for group_name in MODULE_ROLE_GROUPS:
                    group, _created = Group.objects.get_or_create(name=group_name)
                    if group_name in groups:
                        group.permissions.add(permission)
                    else:
                        group.permissions.remove(permission)

    return Response(module_data(config, installed, request.user))

@api_view(["GET", "POST"])
@permission_classes([GestionaraPermission])
def media(request):
    if request.method == "POST":
        serializer = MediaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(uploaded_by=request.user)
        return Response(MediaSerializer(item).data, status=status.HTTP_201_CREATED)

    return Response(MediaSerializer(Media.objects.all(), many=True).data)

@api_view(["PATCH", "DELETE"])
@permission_classes([GestionaraPermission])
def media_detail(request, media_id):
    item = get_object_or_404(Media, pk=media_id)

    if request.method == "DELETE":
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = MediaSerializer(item, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

@api_view(["GET", "POST"])
@permission_classes([GestionaraPermission])
def menus(request):
    if request.method == "POST":
        if not request.user.is_staff:
            return forbidden("Réservé aux administrateurs.")
        serializer = MenuItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    queryset = MenuItem.objects.select_related("page")
    return Response(MenuItemSerializer(queryset, many=True).data)

@api_view(["PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def menu_detail(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id)

    if request.method == "DELETE":
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = MenuItemSerializer(item, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

@api_view(["GET", "PATCH"])
@permission_classes([GestionaraPermission])
def site_settings(request):
    current = SiteSettings.load()

    if request.method == "PATCH":
        if not request.user.is_staff:
            return forbidden("Réservé aux administrateurs.")
        serializer = SiteSettingsSerializer(current, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    return Response(SiteSettingsSerializer(current).data)

@api_view(["GET", "POST"])
@permission_classes([GestionaraPermission])
def documents(request):
    if request.method == "POST":
        serializer = DocumentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save(uploaded_by=request.user)
        return Response(DocumentSerializer(document).data, status=status.HTTP_201_CREATED)

    return Response(DocumentSerializer(Document.objects.all(), many=True).data)

@api_view(["PATCH", "DELETE"])
@permission_classes([GestionaraPermission])
def document_detail(request, document_id):
    document = get_object_or_404(Document, pk=document_id)

    if request.method == "DELETE":
        document.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = DocumentSerializer(document, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

@api_view(["GET", "PATCH"])
@permission_classes([GestionaraPermission])
def site_style(request):
    current = SiteStyle.load()

    if request.method == "PATCH":
        if not request.user.is_staff:
            return forbidden("Réservé aux administrateurs.")
        serializer = SiteStyleSerializer(current, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    return Response(SiteStyleSerializer(current).data)

@api_view(["GET", "PATCH"])
@permission_classes([GestionaraPermission])
def site_identity(request):
    current = SiteIdentity.load()

    if request.method == "PATCH":
        if not request.user.is_staff:
            return forbidden("Réservé aux administrateurs.")
        serializer = SiteIdentitySerializer(current, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    return Response(SiteIdentitySerializer(current).data)

STATS_PERIODS = (7, 30, 90)

@api_view(["GET"])
@permission_classes([GestionaraPermission])
def stats(request):
    try:
        days = int(request.query_params.get("days", 30))
    except ValueError:
        days = 0
    if days not in STATS_PERIODS:
        return Response({"detail": "Période inconnue : 7, 30 ou 90 jours."}, status=status.HTTP_400_BAD_REQUEST)
    return Response(analytics.dashboard_stats(days))

def index(request):
    # Home page chosen in Gestionara, or its translation in the requested language
    home_page = SiteIdentity.load().home_page
    if home_page:
        page = home_page.translation_group().filter(language=translation.get_language()).first()
        if page and page.is_live():
            return render_cms_page(request, page, home=True)
    return render(request, "voxeling_main/index.html")

CONTACT_MAX_PER_HOUR = 5

def contact(request):
    if request.method == "POST":
        form = ClientContactForm(request.POST)
        if form.is_valid():
            # Robots are shown the usual confirmation, without anything being sent
            if form.is_spam():
                return redirect("success")
            if security.rate_limited(request, "contact", CONTACT_MAX_PER_HOUR, 60 * 60):
                form.add_error(None, _("Vous avez déjà envoyé plusieurs messages. Réessayez dans une heure."))
            else:
                data = form.cleaned_data
                mail = EmailMessage(
                    subject=f"Nouveau message de contact = {data['name']} {data['firstname']}",
                    body=(
                        f"Nom: {data['name']} {data['firstname']}\n"
                        f"E-mail : {data['email']}\n"
                        f"Téléphone : {data['telephone'] or 'Non renseigné'}\n"
                        f"Entreprise : {data['company'] or 'Non renseigné'}\n"
                        f"Message : \n{data['message']}"
                    ),
                    to=[settings.CONTACT_EMAIL],
                    reply_to=[data["email"]]
                )
                try:
                    mail.send(fail_silently=False)
                except (SMTPException, OSError, ValueError):
                    form.add_error(None, _("Votre message n'a pas pu être envoyé. Réessayez plus tard."))
                else:
                    analytics.record_contact()
                    return redirect("success")
    else:
        form = ClientContactForm()

    return render(request, "voxeling_main/contact.html", {"form": form})

def success(request):
    return render(request, "voxeling_main/success.html")

def legal(request):
    return render(request, "voxeling_main/legal.html")

def privacy(request):
    return render(request, "voxeling_main/privacy.html")

def cgv(request):
    return render(request, "voxeling_main/cgv.html")

def plan(request):
    return render(request, "voxeling_main/plan.html")

@login_required(login_url="gestionara-login")
def gestionara(request, route=None):
    if not (
        request.user.is_staff
        or request.user.groups.filter(name="Employee").exists()
    ):
        raise PermissionDenied
    return render(request, "gestionara/index.html")



def render_cms_page(request, page, preview=False, home=False):
    blocks = blocks_for_display(page.content)
    context = {
        "page": page,
        "blocks": blocks,
        "preview": preview
    }
    if any(block["type"] == "contact_form" for block in blocks):
        context["form"] = ClientContactForm()

    # For the language switch: this page's live translations
    request.page_translations = {
        translated.language: translated.get_absolute_url()
        for translated in page.translation_group().exclude(pk=page.pk)
        if translated.is_live()
    }
    request.page_translations[page.language] = request.path_info
    if home:
        # On the home page, the language switch leads to the other language's home
        home_urls = {}
        for language in request.page_translations:
            with translation.override(language):
                home_urls[language] = reverse("index")
        request.page_translations = home_urls

    # The page renders in its own language, even in preview
    with translation.override(page.language):
        return render(request, "voxeling_main/cms_page.html", context)

def cms_page(request, slug):
    page = get_object_or_404(Page, slug=slug, language=translation.get_language())
    if not page.is_live():
        raise Http404
    return render_cms_page(request, page)

@login_required(login_url="gestionara-login")
def gestionara_preview(request, page_id):
    if not (
        request.user.is_staff
        or request.user.groups.filter(name="Employee").exists()
    ):
        raise PermissionDenied
    page = get_object_or_404(Page, pk=page_id)
    return render_cms_page(request, page, preview=True)
