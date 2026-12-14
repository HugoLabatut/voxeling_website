"""
-> Gestionara - views.py
-> TaskActive module: API and public views
-> Copyright (c) Voxeling. All rights reserved.
"""

import csv
from smtplib import SMTPException

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Max
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from voxeling_main import security
from voxeling_main.modules import module_permission
from .models import RatePeriod, ThresholdPeriod, WaitlistEntry
from .serializers import (
    RatePeriodPublicSerializer,
    RatePeriodSerializer,
    ThresholdPeriodPublicSerializer,
    ThresholdPeriodSerializer,
    WaitlistEntrySerializer,
)
from .signup import UNCONFIRMED_DAYS, read_token, send_confirmation, sent_too_fast

# Format of rates.json. Increase it only for a change that old versions of the app
# cannot read (a renamed or removed field). Adding a field does not need it.
RATES_FORMAT_VERSION = 1

SIGNUP_MAX_PER_HOUR = 5
EMAIL_MAX_LENGTH = 254


# Public: rates.json

@require_GET
@cache_control(public=True, max_age=3600)
def rates_json(request):
    # Public on purpose: the app and the simulator read it without an account.
    # Module disabled -> 404, handled by Gestionara before this view.
    rate_periods = RatePeriod.objects.order_by("country", "activity", "start_date")
    threshold_periods = ThresholdPeriod.objects.order_by("country", "start_date")
    # Lets the app know whether its cached copy is still up to date
    updated_at = max(
        (date for date in (
            rate_periods.aggregate(latest=Max("updated_at"))["latest"],
            threshold_periods.aggregate(latest=Max("updated_at"))["latest"],
        ) if date is not None),
        default=None,
    )
    return JsonResponse(
        {
            "version": RATES_FORMAT_VERSION,
            "updatedAt": updated_at.isoformat() if updated_at else None,
            "ratePeriods": RatePeriodPublicSerializer(rate_periods, many=True).data,
            "thresholdPeriods": ThresholdPeriodPublicSerializer(threshold_periods, many=True).data,
        },
        json_dumps_params={"ensure_ascii": False},
    )


# Public: waitlist

def message_page(request, titre, message, status_code=200, action=None):
    return render(
        request,
        "taskactive/page.html",
        {"titre": titre, "message": message, "action": action},
        status=status_code,
    )


@require_POST
def inscription(request):
    # Robots: the usual answer, without anything being saved or sent
    if request.POST.get("website"):
        return redirect("taskactive-site:merci")
    started = read_token(request.POST.get("started", ""))
    if started is None:
        return message_page(
            request, "Formulaire expiré",
            "Ce formulaire a expiré. Rechargez la page, puis inscrivez-vous de nouveau.", 400,
        )
    if sent_too_fast(started):
        return redirect("taskactive-site:merci")

    if security.rate_limited(request, "taskactive_inscription", SIGNUP_MAX_PER_HOUR, 60 * 60):
        return message_page(
            request, "Trop de tentatives",
            "Vous avez déjà fait plusieurs inscriptions. Réessayez dans une heure.", 429,
        )

    email = request.POST.get("email", "").strip().lower()
    try:
        if len(email) > EMAIL_MAX_LENGTH:
            raise ValidationError("too long")
        validate_email(email)
    except ValidationError:
        return message_page(request, "Adresse invalide", "Cette adresse e-mail n'est pas valide.", 400)
    if request.POST.get("consent") != "on":
        return message_page(
            request, "Consentement manquant",
            "Cochez la case de consentement pour vous inscrire.", 400,
        )

    entry, created = WaitlistEntry.objects.get_or_create(email=email, defaults={"consent_at": timezone.now()})
    # Already confirmed: same answer, so the page never reveals who is on the list
    if entry.is_confirmed:
        return redirect("taskactive-site:merci")
    if not created:
        entry.consent_at = timezone.now()
        entry.save(update_fields=["consent_at"])

    try:
        send_confirmation(request, entry)
    except (SMTPException, OSError, ValueError):
        if created:
            entry.delete()
        return message_page(
            request, "Envoi impossible",
            "L'e-mail de confirmation n'a pas pu être envoyé. Réessayez plus tard.", 503,
        )
    return redirect("taskactive-site:merci")


@require_GET
def merci(request):
    return message_page(
        request, "Vérifiez votre boîte mail",
        "Si cette adresse n'est pas déjà inscrite, un e-mail de confirmation vient de vous être envoyé. "
        f"Ouvrez le lien qu'il contient pour confirmer votre inscription : sans confirmation, "
        f"votre adresse sera supprimée sous {UNCONFIRMED_DAYS} jours.",
    )


# Confirmation and unsubscription ask for a click on a button (POST):
# mail scanners open links (GET) without the person knowing.

@require_http_methods(["GET", "POST"])
def confirmation(request, token):
    entry = get_object_or_404(WaitlistEntry, token=token)
    if request.method == "POST":
        if not entry.is_confirmed:
            entry.confirmed_at = timezone.now()
            entry.save(update_fields=["confirmed_at"])
        return message_page(
            request, "Inscription confirmée",
            "Merci ! Vous serez prévenu par e-mail de la sortie de TaskActive.",
        )
    if entry.is_confirmed:
        return message_page(request, "Inscription déjà confirmée", "Votre inscription est déjà confirmée.")
    return message_page(
        request, "Confirmer votre inscription",
        "Confirmez votre inscription à la liste d'attente de TaskActive.",
        action="Confirmer mon inscription",
    )


@require_http_methods(["GET", "POST"])
def desinscription(request, token):
    entry = get_object_or_404(WaitlistEntry, token=token)
    if request.method == "POST":
        # GDPR: the address is deleted, not kept as "unsubscribed"
        entry.delete()
        return message_page(
            request, "Désinscription faite",
            "Votre adresse a été supprimée de la liste d'attente de TaskActive.",
        )
    return message_page(
        request, "Se désinscrire",
        "Supprimer votre adresse de la liste d'attente de TaskActive ?",
        action="Me désinscrire",
    )


# API: back office (Gestionara screens)

def detail(request, instance, serializer_class):
    if request.method == "DELETE":
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = serializer_class(instance, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


def listing(request, queryset, serializer_class):
    if request.method == "POST":
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer_class(queryset, many=True).data)


@api_view(["GET"])
@permission_classes([module_permission("taskactive", "consulter_liste_attente")])
def resume(request):
    return Response({
        "confirmes": WaitlistEntry.confirmed().count(),
        "en_attente": WaitlistEntry.objects.filter(confirmed_at__isnull=True).count(),
    })


@api_view(["GET", "POST"])
@permission_classes([module_permission("taskactive", "gerer_taux")])
def rate_periods(request):
    return listing(request, RatePeriod.objects.all(), RatePeriodSerializer)


@api_view(["PATCH", "DELETE"])
@permission_classes([module_permission("taskactive", "gerer_taux")])
def rate_period_detail(request, period_id):
    return detail(request, get_object_or_404(RatePeriod, pk=period_id), RatePeriodSerializer)


@api_view(["GET", "POST"])
@permission_classes([module_permission("taskactive", "gerer_taux")])
def threshold_periods(request):
    return listing(request, ThresholdPeriod.objects.all(), ThresholdPeriodSerializer)


@api_view(["PATCH", "DELETE"])
@permission_classes([module_permission("taskactive", "gerer_taux")])
def threshold_period_detail(request, period_id):
    return detail(request, get_object_or_404(ThresholdPeriod, pk=period_id), ThresholdPeriodSerializer)


@api_view(["GET"])
@permission_classes([module_permission("taskactive", "consulter_liste_attente")])
def waitlist(request):
    return Response(WaitlistEntrySerializer(WaitlistEntry.objects.all(), many=True).data)


@api_view(["DELETE"])
@permission_classes([module_permission("taskactive", "consulter_liste_attente")])
def waitlist_entry_detail(request, entry_id):
    get_object_or_404(WaitlistEntry, pk=entry_id).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


def csv_cell(value):
    # A cell starting with = + - @ would be run as a formula by a spreadsheet
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


@api_view(["GET"])
@permission_classes([module_permission("taskactive", "consulter_liste_attente")])
def waitlist_export(request):
    # Confirmed addresses only: the others have not agreed yet
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="taskactive-liste-attente.csv"'
    response.write("﻿")  # BOM: Excel reads the accents correctly
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["e-mail", "confirmé le"])
    for entry in WaitlistEntry.confirmed().order_by("confirmed_at"):
        writer.writerow([csv_cell(entry.email), timezone.localtime(entry.confirmed_at).strftime("%d/%m/%Y %H:%M")])
    return response
