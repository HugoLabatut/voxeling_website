"""
-> Gestionara - services.py
-> Invoicing operations: issue, refresh, credit notes, sync
-> Copyright (c) Voxeling. All rights reserved.
"""

import logging
from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from ..models import Invoice, InvoiceCustomer, InvoiceLine, InvoicingSettings, ReceivedInvoice, VAT_RATES
from .connectors import get_connector
from .errors import InvoicingError, PlatformError
from .lifecycle import FINAL_CODES

logger = logging.getLogger(__name__)

UNITS = ("unité", "heure", "jour", "nuit", "forfait")
MAX_LINES = 200
# Issued invoice statuses are tracked for one year
SYNC_DAYS = 365
# One issue at a time per site (shared cache): a double click or two users
# must not create two numbered invoices at the platform
ISSUE_LOCK_KEY = "gestionara:invoicing:issuing"
ISSUE_LOCK_SECONDS = 120

def check_lines(lines, credit_note=False):
    if not lines:
        raise InvoicingError("Une facture contient au moins une ligne.")
    if len(lines) > MAX_LINES:
        raise InvoicingError(f"Une facture contient au plus {MAX_LINES} lignes.")
    for number, line in enumerate(lines, start=1):
        if credit_note and line["quantity"] >= 0:
            raise InvoicingError(f"Ligne {number} : dans un avoir, la quantité est négative.")
        if not credit_note and line["quantity"] <= 0:
            raise InvoicingError(f"Ligne {number} : la quantité doit être positive.")
        if line["unit_price"] < 0:
            raise InvoicingError(f"Ligne {number} : le prix unitaire ne peut pas être négatif.")

@transaction.atomic
def create_draft_invoice(customer, lines, source_module="", source_ref="", created_by=None, due_days=None):
    # For modules: creates a draft that a user reviews, then issues from Gestionara.
    # lines: [{"title", "quantity", "unit_price" (excl. VAT), "vat_rate" ("20"...), "description"?, "unit"?}]
    if not isinstance(customer, InvoiceCustomer):
        raise InvoicingError("Client inconnu.")
    cleaned = []
    for line in lines:
        vat_rate = str(line.get("vat_rate", "20"))
        if vat_rate not in VAT_RATES:
            raise InvoicingError(f"Taux de TVA inconnu : {vat_rate} %.")
        unit = line.get("unit", "")
        if unit and unit not in UNITS:
            raise InvoicingError(f"Unité inconnue : {unit}.")
        cleaned.append({
            "title": str(line["title"])[:40],
            "description": str(line.get("description", ""))[:300],
            "quantity": Decimal(str(line["quantity"])),
            "unit": unit,
            "unit_price": Decimal(str(line["unit_price"])),
            "vat_rate": Decimal(vat_rate),
        })
    check_lines(cleaned)

    invoice = Invoice.objects.create(
        customer=customer,
        source_module=source_module,
        source_ref=source_ref,
        created_by=created_by,
    )
    InvoiceLine.objects.bulk_create(InvoiceLine(invoice=invoice, position=index, **line) for index, line in enumerate(cleaned))
    return invoice

def active_connector():
    invoicing_settings = InvoicingSettings.load()
    if not invoicing_settings.connector:
        raise InvoicingError("Aucune plateforme de facturation choisie : choisissez-en une dans les paramètres de facturation.")
    connector = get_connector(invoicing_settings.connector)
    if not connector.connected:
        raise InvoicingError(f"{connector.label} n'est pas connecté : connectez-le dans les paramètres de facturation.")
    return connector, invoicing_settings

def invoice_connector(invoice):
    connector = get_connector(invoice.connector)
    if not connector.connected:
        raise InvoicingError(f"{connector.label} n'est plus connecté : reconnectez-le dans les paramètres de facturation.")
    return connector

def remember_error(invoice, error):
    # The error stays on the invoice until the next successful attempt
    Invoice.objects.filter(pk=invoice.pk).update(sync_error=str(error))
    invoice.sync_error = str(error)

def issue_invoice(invoice):
    if not cache.add(ISSUE_LOCK_KEY, invoice.pk, ISSUE_LOCK_SECONDS):
        raise InvoicingError("Une facture est déjà en cours d'émission : réessayez dans un instant.")
    try:
        # Read again under the lock: another request may have just issued it
        invoice.refresh_from_db()
        return issue_locked_invoice(invoice)
    finally:
        cache.delete(ISSUE_LOCK_KEY)

def issue_locked_invoice(invoice):
    # Retry after a failed send: the invoice already exists on the platform
    retry = bool(invoice.remote_id and invoice.sync_error and not invoice.einvoice_sent)
    if invoice.status != Invoice.Status.DRAFT and not retry:
        raise InvoicingError("Seul un brouillon peut être émis.")
    lines = list(invoice.lines.values("quantity", "unit_price", "vat_rate"))
    check_lines(lines, credit_note=invoice.kind == Invoice.Kind.CREDIT_NOTE)

    connector, invoicing_settings = active_connector()
    if invoicing_settings.vat_exempt and any(line["vat_rate"] != 0 for line in lines):
        raise InvoicingError("Votre entreprise est en franchise de TVA : toutes les lignes doivent être à 0 %.")
    if not invoicing_settings.vat_exempt and any(line["vat_rate"] == 0 for line in lines):
        raise InvoicingError("Une ligne à 0 % de TVA demande une mention d'exonération : non prise en charge pour l'instant.")

    if invoice.kind == Invoice.Kind.CREDIT_NOTE:
        credited = invoice.credited_invoice
        if credited is None or not credited.remote_id or credited.connector != connector.name:
            raise InvoicingError("L'avoir doit porter sur une facture émise avec la même plateforme.")
        credited_total = credited.totals()["total_ttc"]
        already = sum(
            (note.totals()["total_ttc"] for note in credited.credit_notes.exclude(pk=invoice.pk).exclude(status=Invoice.Status.DRAFT)),
            Decimal("0"),
        )
        if -(already + invoice.totals()["total_ttc"]) > credited_total:
            raise InvoicingError("Les avoirs dépasseraient le montant de la facture.")
    elif not invoicing_settings.iban:
        raise InvoicingError("Indiquez l'IBAN qui reçoit les paiements dans les paramètres de facturation.")

    today = timezone.localdate()
    invoice.issue_date = invoice.issue_date or today
    invoice.due_date = invoice.due_date or invoice.issue_date + timedelta(days=invoicing_settings.default_due_days)
    if invoice.due_date < invoice.issue_date:
        raise InvoicingError("L'échéance ne peut pas précéder la date d'émission.")
    if invoice.issued_at is None:
        invoice.issued_at = timezone.now()
    invoice.save(update_fields=["issue_date", "due_date", "issued_at"])

    try:
        connector.issue(invoice, invoicing_settings)
    except InvoicingError as error:
        remember_error(invoice, error)
        raise
    return invoice

def refresh_invoice(invoice):
    if not invoice.remote_id:
        raise InvoicingError("Cette facture n'a pas encore été émise.")
    try:
        invoice_connector(invoice).refresh(invoice)
    except InvoicingError as error:
        remember_error(invoice, error)
        raise
    return invoice

def mark_invoice_paid(invoice, paid_at=None):
    if invoice.kind != Invoice.Kind.INVOICE or invoice.status != Invoice.Status.ISSUED:
        raise InvoicingError("Seule une facture émise et non payée peut être marquée payée.")
    paid_at = paid_at or timezone.localdate()
    if paid_at > timezone.localdate():
        raise InvoicingError("La date de paiement ne peut pas être dans le futur.")
    invoice_connector(invoice).mark_paid(invoice, paid_at)
    return invoice

def cancel_invoice(invoice):
    if invoice.kind != Invoice.Kind.INVOICE or invoice.status != Invoice.Status.ISSUED:
        raise InvoicingError("Seule une facture émise et non payée peut être annulée ; sinon, faites un avoir.")
    if invoice.einvoice_sent:
        # A sent invoice can't be canceled: issue a credit note instead
        raise InvoicingError("Cette facture a été transmise à votre client : annulez-la par un avoir.")
    invoice_connector(invoice).cancel(invoice)
    return invoice

@transaction.atomic
def create_credit_note(invoice, reason, created_by=None):
    if invoice.kind != Invoice.Kind.INVOICE or invoice.status not in (Invoice.Status.ISSUED, Invoice.Status.PAID):
        raise InvoicingError("Un avoir porte sur une facture émise.")
    reason = reason.strip()
    if not reason:
        raise InvoicingError("Indiquez le motif de l'avoir.")
    note = Invoice.objects.create(
        kind=Invoice.Kind.CREDIT_NOTE,
        customer=invoice.customer,
        credited_invoice=invoice,
        reason=reason[:500],
        created_by=created_by,
    )
    # Full credit note by default: every line negated, to adjust before issuing
    InvoiceLine.objects.bulk_create(
        InvoiceLine(
            invoice=note,
            position=line.position,
            title=line.title,
            description=line.description,
            quantity=-line.quantity,
            unit=line.unit,
            unit_price=line.unit_price,
            vat_rate=line.vat_rate,
        )
        for line in invoice.lines.all()
    )
    return note

def sync_received():
    connector, _ = active_connector()
    count = 0
    for data in connector.received_invoices():
        remote_id = data.pop("remote_id")
        ReceivedInvoice.objects.update_or_create(connector=connector.name, remote_id=remote_id, defaults=data)
        count += 1
    return count

def sync_all():
    # Scheduled task: issued invoice statuses, then received invoices
    since = timezone.now() - timedelta(days=SYNC_DAYS)
    refreshed = failed = 0
    invoices = Invoice.objects.exclude(remote_id="").exclude(status=Invoice.Status.CANCELED).filter(issued_at__gte=since)
    for invoice in invoices:
        if invoice.last_event_code in FINAL_CODES and invoice.status == Invoice.Status.PAID:
            continue
        try:
            refresh_invoice(invoice)
            refreshed += 1
        except (InvoicingError, PlatformError) as error:
            logger.warning("Facture %s : %s", invoice.pk, error)
            failed += 1
    try:
        received = sync_received()
    except InvoicingError as error:
        logger.warning("Factures reçues : %s", error)
        received = 0
    return {"refreshed": refreshed, "failed": failed, "received": received}
