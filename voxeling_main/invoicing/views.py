import secrets
from datetime import timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission, IsAdminUser
from rest_framework.response import Response

from ..models import Invoice, InvoiceCustomer, InvoicingSettings, ReceivedInvoice
from . import services
from .connectors import CONNECTORS, get_connector
from .crypto import encryption_ready
from .errors import InvoicingError
from .lifecycle import PROBLEM_CODES
from .serializers import InvoiceCustomerSerializer, InvoiceListSerializer, InvoiceSerializer
from .serializers import InvoicingSettingsSerializer, ReceivedInvoiceSerializer

OAUTH_STATE_KEY = "invoicing-oauth-state"

def can_invoice(user):
    return user.is_authenticated and (user.is_staff or user.has_perm("voxeling_main.manage_invoices"))

class InvoicingPermission(BasePermission):
    # Administrateurs, et utilisateurs à qui un administrateur a donné « Gérer les factures »
    def has_permission(self, request, view):
        return can_invoice(request.user)

def failure(error):
    return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

def callback_url(request, name):
    return request.build_absolute_uri(reverse("gestionara-invoicing-callback", args=[name]))

# Paramètres et connexion aux plateformes

def connectors_data():
    data = []
    for name, connector_class in CONNECTORS.items():
        connector = connector_class()
        connection = connector.connection
        data.append({
            "name": name,
            "label": connector.label,
            "configured": connector.is_configured(),
            "connected": connection is not None,
            "account_name": connection.account_name if connection else "",
            "connected_at": connection.connected_at if connection else None,
            "last_error": connection.last_error if connection else "",
        })
    return data

@api_view(["GET", "PATCH"])
@permission_classes([InvoicingPermission])
def invoicing_settings(request):
    current = InvoicingSettings.load()

    if request.method == "PATCH":
        if not request.user.is_staff:
            return Response({"detail": "Réservé aux administrateurs."}, status=status.HTTP_403_FORBIDDEN)
        serializer = InvoicingSettingsSerializer(current, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        connector = serializer.validated_data.get("connector", current.connector)
        if connector and connector not in CONNECTORS:
            return failure("Plateforme de facturation inconnue.")
        serializer.save()

    return Response({
        **InvoicingSettingsSerializer(current).data,
        "connectors": connectors_data(),
        "encryption_ready": encryption_ready(),
    })

@api_view(["POST", "DELETE"])
@permission_classes([IsAdminUser])
def connector_detail(request, name):
    if name not in CONNECTORS:
        return failure("Plateforme de facturation inconnue.")
    connector = get_connector(name)

    if request.method == "DELETE":
        connector.disconnect()
        current = InvoicingSettings.load()
        if current.connector == name:
            current.connector = ""
            current.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if not connector.is_configured():
        return failure(f"La connexion à {connector.label} n'est pas configurée sur le serveur (identifiants de l'application).")
    if not encryption_ready():
        return failure("La clé de chiffrement GESTIONARA_ENCRYPTION_KEY n'est pas configurée sur le serveur.")
    # Jeton anti-falsification de la redirection, vérifié au retour
    state = secrets.token_urlsafe(32)
    request.session[OAUTH_STATE_KEY] = {"connector": name, "state": state}
    return Response({"url": connector.authorize_url(state, callback_url(request, name))})

@login_required(login_url="gestionara-login")
def connector_callback(request, name):
    # Retour de la plateforme après autorisation : redirige vers les paramètres de facturation de Gestionara
    expected = request.session.pop(OAUTH_STATE_KEY, None)
    settings_url = "/gestionara/invoicing/settings"
    if not request.user.is_staff:
        return redirect(f"{settings_url}?{urlencode({'error': 'Réservé aux administrateurs.'})}")
    if (
        name not in CONNECTORS
        or not expected
        or expected["connector"] != name
        or not secrets.compare_digest(expected["state"], request.GET.get("state", ""))
    ):
        return redirect(f"{settings_url}?{urlencode({'error': 'Connexion refusée : recommencez depuis Gestionara.'})}")
    if "code" not in request.GET:
        return redirect(f"{settings_url}?{urlencode({'error': 'Connexion annulée.'})}")
    try:
        get_connector(name).connect(request.GET["code"], callback_url(request, name), request.user)
    except InvoicingError as error:
        return redirect(f"{settings_url}?{urlencode({'error': str(error)})}")

    current = InvoicingSettings.load()
    if not current.connector:
        current.connector = name
        current.save()
    return redirect(f"{settings_url}?{urlencode({'connected': name})}")

# Clients

@api_view(["GET", "POST"])
@permission_classes([InvoicingPermission])
def customers(request):
    if request.method == "POST":
        serializer = InvoiceCustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    queryset = InvoiceCustomer.objects.all()
    search = request.query_params.get("search", "").strip()
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(last_name__icontains=search) | Q(first_name__icontains=search)
            | Q(email__icontains=search) | Q(siren__startswith=search)
        )
    return Response(InvoiceCustomerSerializer(queryset, many=True).data)

@api_view(["PATCH", "DELETE"])
@permission_classes([InvoicingPermission])
def customer_detail(request, customer_id):
    customer = get_object_or_404(InvoiceCustomer, pk=customer_id)

    if request.method == "DELETE":
        if customer.invoices.exists():
            return failure("Ce client a des factures : il ne peut pas être supprimé.")
        customer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = InvoiceCustomerSerializer(customer, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

# Factures

@api_view(["GET", "POST"])
@permission_classes([InvoicingPermission])
def invoices(request):
    if request.method == "POST":
        serializer = InvoiceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invoice = serializer.save(created_by=request.user)
        return Response(InvoiceSerializer(invoice).data, status=status.HTTP_201_CREATED)

    queryset = Invoice.objects.select_related("customer", "credited_invoice").prefetch_related("lines")
    if request.query_params.get("status") in Invoice.Status.values:
        queryset = queryset.filter(status=request.query_params["status"])
    if request.query_params.get("kind") in Invoice.Kind.values:
        queryset = queryset.filter(kind=request.query_params["kind"])
    return Response(InvoiceListSerializer(queryset[:500], many=True).data)

@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([InvoicingPermission])
def invoice_detail(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)

    if request.method != "GET" and invoice.status != Invoice.Status.DRAFT:
        return failure("Une facture émise ne se modifie plus et ne se supprime pas : faites un avoir.")
    if request.method == "DELETE":
        invoice.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        serializer = InvoiceSerializer(invoice, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        invoice = serializer.save()

    return Response(InvoiceSerializer(invoice).data)

INVOICE_ACTIONS = ("issue", "refresh", "paid", "cancel", "credit-note")

@api_view(["POST"])
@permission_classes([InvoicingPermission])
def invoice_action(request, invoice_id, action):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    if action not in INVOICE_ACTIONS:
        return failure("Action inconnue.")
    try:
        if action == "issue":
            services.issue_invoice(invoice)
        elif action == "refresh":
            services.refresh_invoice(invoice)
        elif action == "paid":
            paid_at = parse_date(str(request.data.get("paid_at", ""))) if request.data.get("paid_at") else None
            services.mark_invoice_paid(invoice, paid_at)
        elif action == "cancel":
            services.cancel_invoice(invoice)
        else:
            invoice = services.create_credit_note(invoice, str(request.data.get("reason", "")), request.user)
            return Response(InvoiceSerializer(invoice).data, status=status.HTTP_201_CREATED)
    except InvoicingError as error:
        return failure(error)
    invoice.refresh_from_db()
    return Response(InvoiceSerializer(invoice).data)

@api_view(["GET"])
@permission_classes([InvoicingPermission])
def invoice_document(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    if not invoice.attachment_id:
        return failure("Le document n'est pas encore prêt : actualisez la facture dans quelques secondes.")
    try:
        return Response({"url": services.invoice_connector(invoice).document_url(invoice.attachment_id)})
    except InvoicingError as error:
        return failure(error)

# Factures reçues

@api_view(["GET", "POST"])
@permission_classes([InvoicingPermission])
def received_invoices(request):
    if request.method == "POST":
        try:
            services.sync_received()
        except InvoicingError as error:
            return failure(error)
    return Response(ReceivedInvoiceSerializer(ReceivedInvoice.objects.all()[:500], many=True).data)

@api_view(["GET"])
@permission_classes([InvoicingPermission])
def received_document(request, received_id):
    received = get_object_or_404(ReceivedInvoice, pk=received_id)
    if not received.attachment_id:
        return failure("Pas de document pour cette facture.")
    try:
        return Response({"url": get_connector(received.connector).document_url(received.attachment_id)})
    except InvoicingError as error:
        return failure(error)

# Tableau de bord

@api_view(["GET"])
@permission_classes([InvoicingPermission])
def summary(request):
    today = timezone.localdate()
    issued = Invoice.objects.filter(kind=Invoice.Kind.INVOICE, status=Invoice.Status.ISSUED).prefetch_related("lines")
    unpaid_total = sum((invoice.totals()["total_ttc"] for invoice in issued), Decimal("0"))
    problems = [
        invoice.pk for invoice in Invoice.objects.exclude(lifecycle=[]).filter(issued_at__gte=timezone.now() - timedelta(days=365))
        if invoice.last_event_code in PROBLEM_CODES
    ]
    return Response({
        "drafts": Invoice.objects.filter(status=Invoice.Status.DRAFT).count(),
        "unpaid": issued.count(),
        "unpaid_total": str(unpaid_total),
        "overdue": issued.filter(due_date__lt=today).count(),
        "problems": len(problems),
        "errors": Invoice.objects.exclude(sync_error="").count(),
        "received_to_pay": ReceivedInvoice.objects.exclude(status__in=("paid", "archived", "rejected", "discarded")).count(),
    })
