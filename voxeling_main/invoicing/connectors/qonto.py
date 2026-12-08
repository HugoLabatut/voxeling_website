from datetime import timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from ...models import Invoice, PlatformConnection
from ..crypto import decrypt, encrypt
from ..errors import InvoicingError, PlatformError
from ..http import request_json
from .base import Connector

# Droits demandés à l'utilisateur Qonto (offline_access : rester connecté plus d'une heure).
# Pas de organization.read : il donne accès aux comptes bancaires et demande une licence DSP2 ;
# l'IBAN qui reçoit les paiements est saisi dans les paramètres.
SCOPES = (
    "offline_access",
    "client.read",
    "client.write",
    "client_invoice.write",
    "client_invoices.read",
    "supplier_invoice.read",
    "attachment.read",
)

# Unités de Gestionara vers celles de Qonto (codes EN 16931) ; les autres deviennent « unit »
UNITS = {"heure": "hour", "jour": "day"}

# Franchise en base de TVA (art. 293 B du CGI)
VAT_EXEMPTION_REASON = "S293B"
VAT_EXEMPTION_MENTION = "TVA non applicable, art. 293 B du CGI"

STATUSES = {
    "draft": Invoice.Status.DRAFT,
    "unpaid": Invoice.Status.ISSUED,
    "paid": Invoice.Status.PAID,
    "canceled": Invoice.Status.CANCELED,
}

RECONNECT = "La connexion à Qonto a expiré : reconnectez Qonto dans les paramètres de facturation."

def decimal_string(value):
    # Qonto attend des décimaux en texte : "20.00", "0.055"
    text = format(Decimal(value).normalize(), "f")
    return text if text != "-0" else "0"

def amount(value):
    if isinstance(value, dict):
        value = value.get("value")
    return Decimal(str(value)) if value not in (None, "") else None

class QontoConnector(Connector):
    name = "qonto"
    label = "Qonto"

    # Connexion

    def is_configured(self):
        return bool(settings.QONTO_CLIENT_ID and settings.QONTO_CLIENT_SECRET)

    def authorize_url(self, state, redirect_uri):
        query = urlencode({
            "client_id": settings.QONTO_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "state": state,
        })
        return f"{settings.QONTO_OAUTH_URL}/oauth2/auth?{query}"

    def token_request(self, form):
        return request_json("POST", f"{settings.QONTO_OAUTH_URL}/oauth2/token", form={
            **form,
            "client_id": settings.QONTO_CLIENT_ID,
            "client_secret": settings.QONTO_CLIENT_SECRET,
        })

    def store_tokens(self, connection, tokens):
        connection.access_token = encrypt(tokens["access_token"])
        # Le jeton de renouvellement ne sert qu'une fois : Qonto en donne un nouveau à chaque renouvellement
        connection.refresh_token = encrypt(tokens.get("refresh_token", ""))
        connection.expires_at = timezone.now() + timedelta(seconds=int(tokens.get("expires_in", 3600)))

    def connect(self, code, redirect_uri, user):
        try:
            tokens = self.token_request({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri})
        except PlatformError:
            raise InvoicingError("Qonto a refusé la connexion : recommencez depuis les paramètres de facturation.")
        if "access_token" not in tokens:
            raise InvoicingError("Qonto n'a pas renvoyé d'accès : recommencez la connexion.")

        connection = self.connection or PlatformConnection(connector=self.name)
        self.store_tokens(connection, tokens)
        connection.connected_by = user
        connection.last_error = ""
        connection.save()
        self.connection = connection
        return connection

    def access_token(self):
        if self.connection is None:
            raise InvoicingError("Qonto n'est pas connecté : connectez-le dans les paramètres de facturation.")
        if self.connection.expires_at and self.connection.expires_at <= timezone.now() + timedelta(seconds=60):
            self.renew()
        return decrypt(self.connection.access_token)

    def renew(self):
        # Verrou : deux processus ne doivent pas utiliser le même jeton de renouvellement
        with transaction.atomic():
            connection = PlatformConnection.objects.select_for_update().get(pk=self.connection.pk)
            if connection.expires_at and connection.expires_at > timezone.now() + timedelta(seconds=60):
                self.connection = connection
                return
            refresh_token = decrypt(connection.refresh_token)
            if not refresh_token:
                raise InvoicingError(RECONNECT)
            try:
                tokens = self.token_request({"grant_type": "refresh_token", "refresh_token": refresh_token})
            except PlatformError as error:
                if error.status in (400, 401):
                    connection.last_error = RECONNECT
                    connection.save(update_fields=["last_error"])
                    raise InvoicingError(RECONNECT)
                raise
            self.store_tokens(connection, tokens)
            connection.last_error = ""
            connection.save()
            self.connection = connection

    def api(self, method, path, body=None):
        headers = {"Authorization": f"Bearer {self.access_token()}"}
        try:
            return request_json(method, f"{settings.QONTO_API_URL}/v2/{path}", headers=headers, json_body=body)
        except PlatformError as error:
            if error.status == 401:
                raise InvoicingError(RECONNECT)
            if error.status == 403:
                raise PlatformError(
                    "Qonto refuse l'opération : vérifiez que la facturation électronique est activée sur le compte Qonto "
                    "et que le SIREN de l'entreprise est inscrit à l'annuaire.",
                    status=403,
                )
            raise

    # Clients

    def client_payload(self, customer):
        payload = {
            "kind": customer.kind,
            "email": customer.email or None,
            "currency": "EUR",
            "locale": "fr",
            "billing_address": {
                "street_address": customer.street_address,
                "city": customer.city,
                "zip_code": customer.zip_code,
                "country_code": customer.country_code,
            },
        }
        if customer.kind == customer.Kind.COMPANY:
            payload["name"] = customer.name
        else:
            payload["first_name"] = customer.first_name
            payload["last_name"] = customer.last_name
        if customer.siren:
            payload["tax_identification_number"] = customer.siren
            # Adresse de facturation électronique : le SIREN, inscrit à l'annuaire
            payload["e_invoicing_address"] = customer.siren[:9]
        if customer.vat_number:
            payload["vat_number"] = customer.vat_number
        return {key: value for key, value in payload.items() if value is not None}

    def ensure_client(self, customer):
        remote_id = customer.remote_ids.get(self.name)
        if remote_id:
            return self.api("GET", f"clients/{remote_id}").get("client", {})
        client = self.api("POST", "clients", self.client_payload(customer)).get("client", {})
        customer.remote_ids = {**customer.remote_ids, self.name: client["id"]}
        customer.save(update_fields=["remote_ids"])
        return client

    # Factures

    def items(self, invoice, vat_exempt):
        items = []
        for line in invoice.lines.all():
            item = {
                "title": line.title,
                "quantity": decimal_string(line.quantity),
                "unit_price": {"value": decimal_string(line.unit_price), "currency": "EUR"},
                "vat_rate": decimal_string(line.vat_rate / 100),
            }
            if line.description:
                item["description"] = line.description
            if line.unit:
                item["unit"] = UNITS.get(line.unit, "unit")
            if vat_exempt:
                item["vat_exemption_reason"] = VAT_EXEMPTION_REASON
            items.append(item)
        return items

    def issue(self, invoice, invoicing_settings):
        if invoice.kind == Invoice.Kind.CREDIT_NOTE:
            return self.issue_credit_note(invoice, invoicing_settings)

        client = self.ensure_client(invoice.customer)
        # Déjà créée lors d'un essai précédent : on ne la crée pas deux fois
        if not invoice.remote_id:
            body = {
                "client_id": client["id"],
                "issue_date": invoice.issue_date.isoformat(),
                "due_date": invoice.due_date.isoformat(),
                "status": "unpaid",
                "currency": "EUR",
                "payment_methods": {"iban": invoicing_settings.iban},
                "items": self.items(invoice, invoicing_settings.vat_exempt),
            }
            if invoicing_settings.terms:
                body["terms_and_conditions"] = invoicing_settings.terms
            if invoicing_settings.vat_exempt:
                body["footer"] = VAT_EXEMPTION_MENTION
            created = self.api("POST", "client_invoices", body).get("client_invoice", {})
            invoice.remote_id = created["id"]
            invoice.connector = self.name
            self.apply(invoice, created)
            invoice.save()

        # Transmission sur le réseau de facturation électronique, si le destinataire y est inscrit
        if client.get("e_invoicing_reachable") and not invoice.einvoice_sent:
            self.api("POST", f"client_invoices/{invoice.remote_id}/send_by_einvoice")
            invoice.einvoice_sent = True
            invoice.save(update_fields=["einvoice_sent"])

    def issue_credit_note(self, invoice, invoicing_settings):
        if invoice.remote_id:
            return
        credited = invoice.credited_invoice
        body = {
            "invoice_id": credited.remote_id,
            "issue_date": invoice.issue_date.isoformat(),
            "currency": "EUR",
            "reason": invoice.reason,
            "items": self.items(invoice, invoicing_settings.vat_exempt),
        }
        created = self.api("POST", "credit_notes", body).get("credit_note", {})
        invoice.remote_id = created["id"]
        invoice.connector = self.name
        invoice.status = Invoice.Status.ISSUED
        self.apply(invoice, created)
        invoice.save()

    def apply(self, invoice, data):
        # Recopie ce que la plateforme sait de la facture
        if data.get("status") in STATUSES and invoice.kind == Invoice.Kind.INVOICE:
            invoice.status = STATUSES[data["status"]]
        invoice.number = data.get("number") or invoice.number
        invoice.public_url = data.get("invoice_url") or data.get("credit_note_url") or invoice.public_url
        invoice.attachment_id = data.get("attachment_id") or invoice.attachment_id
        if data.get("paid_at"):
            invoice.paid_at = parse_date(str(data["paid_at"])[:10])
        events = data.get("einvoicing_lifecycle_events")
        if isinstance(events, list):
            invoice.lifecycle = [
                {
                    "code": int(event["status_code"]),
                    "date": event.get("timestamp", ""),
                    "reason": event.get("reason_message") or event.get("reason") or "",
                }
                for event in events if str(event.get("status_code", "")).isdigit()
            ]
        invoice.synced_at = timezone.now()
        invoice.sync_error = ""

    def refresh(self, invoice):
        if invoice.kind == Invoice.Kind.CREDIT_NOTE:
            data = self.api("GET", f"credit_notes/{invoice.remote_id}").get("credit_note", {})
        else:
            data = self.api("GET", f"client_invoices/{invoice.remote_id}").get("client_invoice", {})
        self.apply(invoice, data)
        invoice.save()

    def mark_paid(self, invoice, paid_at):
        data = self.api("POST", f"client_invoices/{invoice.remote_id}/mark_as_paid", {"paid_at": paid_at.isoformat()})
        self.apply(invoice, data.get("client_invoice", {}))
        invoice.status = Invoice.Status.PAID
        invoice.paid_at = paid_at
        invoice.save()

    def cancel(self, invoice):
        data = self.api("POST", f"client_invoices/{invoice.remote_id}/mark_as_canceled")
        self.apply(invoice, data.get("client_invoice", {}))
        invoice.status = Invoice.Status.CANCELED
        invoice.save()

    # Factures reçues

    def received_invoices(self):
        page = 1
        while page:
            data = self.api("GET", f"supplier_invoices?filter[source][]=e_invoicing&per_page=100&page={page}")
            for item in data.get("supplier_invoices", []):
                yield {
                    "remote_id": item["id"],
                    "supplier_name": item.get("supplier_name") or "",
                    "supplier_vat_number": item.get("vat_number") or "",
                    "number": item.get("invoice_number") or item.get("number") or "",
                    "total_amount": amount(item.get("total_amount")),
                    "currency": (item.get("total_amount") or {}).get("currency", "EUR") if isinstance(item.get("total_amount"), dict) else "EUR",
                    "issue_date": parse_date(str(item.get("issue_date") or "")[:10]),
                    "due_date": parse_date(str(item.get("due_date") or "")[:10]),
                    "status": item.get("status") or "",
                    "is_einvoice": bool(item.get("is_einvoice")),
                    "attachment_id": item.get("attachment_id") or "",
                }
            page = (data.get("meta") or {}).get("next_page")

    def document_url(self, attachment_id):
        url = self.api("GET", f"attachments/{attachment_id}").get("attachment", {}).get("url")
        if not url:
            raise InvoicingError("Le document n'est pas encore prêt : réessayez dans quelques secondes.")
        return url
