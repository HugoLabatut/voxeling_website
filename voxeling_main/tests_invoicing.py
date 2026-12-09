"""
-> Gestionara - tests_invoicing.py
-> Tests: e-invoicing
-> Copyright (c) Voxeling. All rights reserved.
"""

import io
import json
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .invoicing import http, services
from .invoicing.crypto import decrypt, encrypt, generate_key
from .invoicing.errors import InvoicingError, PlatformError
from .invoicing.services import create_draft_invoice, sync_all
from .models import Invoice, InvoiceCustomer, InvoicingSettings, PlatformConnection, ReceivedInvoice

User = get_user_model()

TEST_KEY = generate_key()
IBAN = "FR7630006000011234567890189"

class FakeQonto:
    # Fake Qonto server: answers the connector's calls and records each one
    def __init__(self):
        self.calls = []
        self.client_reachable = True
        self.invoice = {}
        self.fail = {}
        self.refresh_count = 0

    def __call__(self, method, url, headers=None, json_body=None, form=None):
        path = urlparse(url).path
        self.calls.append((method, path, json_body or form))
        if (method, path) in self.fail:
            raise self.fail[(method, path)]

        if path == "/oauth2/token":
            if form["grant_type"] == "refresh_token":
                self.refresh_count += 1
            return {"access_token": f"jeton-{len(self.calls)}", "refresh_token": f"renouvellement-{len(self.calls)}", "expires_in": 3600}
        if method == "POST" and path == "/v2/clients":
            return {"client": {"id": "client-1", "e_invoicing_reachable": self.client_reachable}}
        if method == "GET" and path.startswith("/v2/clients/"):
            return {"client": {"id": "client-1", "e_invoicing_reachable": self.client_reachable}}
        if method == "POST" and path == "/v2/client_invoices":
            self.invoice = {"id": "facture-1", "number": "F-2026-001", "status": "unpaid", "invoice_url": "https://qonto.example/f/1"}
            return {"client_invoice": self.invoice}
        if path.endswith("/send_by_einvoice"):
            return {}
        if method == "GET" and path == "/v2/client_invoices/facture-1":
            return {"client_invoice": {**self.invoice, "attachment_id": "piece-1", "einvoicing_lifecycle_events": [
                {"status_code": 200, "timestamp": "2026-12-07T10:00:00Z"},
                {"status_code": 210, "timestamp": "2026-12-08T10:00:00Z", "reason_message": "Commande inconnue"},
            ]}}
        if path.endswith("/mark_as_paid"):
            return {"client_invoice": {**self.invoice, "status": "paid", "paid_at": json_body["paid_at"]}}
        if path.endswith("/mark_as_canceled"):
            return {"client_invoice": {**self.invoice, "status": "canceled"}}
        if method == "POST" and path == "/v2/credit_notes":
            return {"credit_note": {"id": "avoir-1", "number": "A-2026-001", "credit_note_url": "https://qonto.example/a/1"}}
        if path == "/v2/supplier_invoices":
            page = parse_qs(urlparse(url).query).get("page", ["1"])[0]
            if page == "1":
                return {"supplier_invoices": [{"id": "recue-1", "supplier_name": "EDF", "total_amount": {"value": "84.20", "currency": "EUR"}, "issue_date": "2026-12-01", "status": "to_review", "is_einvoice": True, "attachment_id": "piece-9"}], "meta": {"next_page": 2}}
            return {"supplier_invoices": [{"id": "recue-2", "supplier_name": "Orange", "total_amount": "39.99", "status": "paid"}], "meta": {"next_page": None}}
        if path.startswith("/v2/attachments/"):
            return {"attachment": {"url": "https://fichiers.qonto.example/piece.pdf"}}
        raise AssertionError(f"Appel inattendu : {method} {path}")

    def paths(self):
        return [(method, path) for method, path, _ in self.calls]

    def body(self, method, path):
        return next(body for call_method, call_path, body in self.calls if (call_method, call_path) == (method, path))

@override_settings(GESTIONARA_ENCRYPTION_KEY=TEST_KEY, QONTO_CLIENT_ID="id-voxeling", QONTO_CLIENT_SECRET="secret-voxeling")
class InvoicingTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)
        self.employee = User.objects.create_user("employe", "employe@example.com", "Mdp-solide-123")
        self.employee.groups.add(Group.objects.get_or_create(name="Employee")[0])
        self.qonto = FakeQonto()
        patcher = patch("voxeling_main.invoicing.connectors.qonto.request_json", self.qonto)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.customer = InvoiceCustomer.objects.create(
            name="Agence Soleil", siren="123456789", street_address="1 rue de la Mer", zip_code="17000", city="La Rochelle"
        )

    def connect_qonto(self):
        PlatformConnection.objects.create(
            connector="qonto",
            access_token=encrypt("jeton-initial"),
            refresh_token=encrypt("renouvellement-initial"),
            expires_at=timezone.now() + timedelta(hours=1),
        )
        InvoicingSettings.objects.update_or_create(pk=1, defaults={"connector": "qonto", "iban": IBAN})

    def draft(self, **line):
        return create_draft_invoice(self.customer, [{"title": "Nuitée chambre bleue", "quantity": 2, "unit_price": "80.00", "vat_rate": "10", **line}])

    def action(self, invoice, action, data=None):
        return self.client.post(reverse("gestionara-invoicing-invoice-action", args=[invoice.pk, action]), data or {}, format="json")

class InvoicingAccessTests(InvoicingTestCase):
    def test_employee_needs_invoicing_permission(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("gestionara-invoicing-invoices")).status_code, 403)
        self.employee.user_permissions.add(Permission.objects.get(codename="manage_invoices"))
        self.employee = User.objects.get(pk=self.employee.pk)
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("gestionara-invoicing-invoices")).status_code, 200)
        self.assertTrue(self.client.get(reverse("gestionara-current-user")).json()["can_invoice"])

    def test_only_staff_connects_a_platform(self):
        self.employee.user_permissions.add(Permission.objects.get(codename="manage_invoices"))
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-invoicing-connector", args=["qonto"]))
        self.assertEqual(response.status_code, 403)
        response = self.client.patch(reverse("gestionara-invoicing-settings"), {"vat_exempt": True}, format="json")
        self.assertEqual(response.status_code, 403)

class ConnectionTests(InvoicingTestCase):
    def start_connection(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("gestionara-invoicing-connector", args=["qonto"]))
        self.assertEqual(response.status_code, 200)
        return parse_qs(urlparse(response.json()["url"]).query)

    def test_oauth_flow_stores_encrypted_tokens(self):
        query = self.start_connection()
        self.assertEqual(query["client_id"], ["id-voxeling"])
        self.assertIn("offline_access", query["scope"][0].split(" "))
        # No access to bank accounts (PSD2 license)
        self.assertNotIn("organization.read", query["scope"][0].split(" "))
        self.assertTrue(query["redirect_uri"][0].endswith("/api/gestionara/invoicing/qonto/callback/"))

        response = self.client.get(reverse("gestionara-invoicing-callback", args=["qonto"]), {"code": "code-1", "state": query["state"][0]})
        self.assertEqual(response.status_code, 302)
        self.assertIn("connected=qonto", response["Location"])

        connection = PlatformConnection.objects.get(connector="qonto")
        self.assertNotIn("jeton", connection.access_token)
        self.assertTrue(decrypt(connection.access_token).startswith("jeton-"))
        self.assertNotIn(("GET", "/v2/organization"), self.qonto.paths())
        self.assertEqual(InvoicingSettings.load().connector, "qonto")

    def test_callback_rejects_a_forged_state(self):
        self.start_connection()
        response = self.client.get(reverse("gestionara-invoicing-callback", args=["qonto"]), {"code": "code-1", "state": "faux"})
        self.assertIn("error=", response["Location"])
        self.assertFalse(PlatformConnection.objects.exists())
        self.assertNotIn(("POST", "/oauth2/token"), self.qonto.paths())

    @override_settings(GESTIONARA_ENCRYPTION_KEY="")
    def test_connection_needs_an_encryption_key(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("gestionara-invoicing-connector", args=["qonto"]))
        self.assertEqual(response.status_code, 400)
        self.assertIn("GESTIONARA_ENCRYPTION_KEY", response.json()["detail"])

    def test_expired_token_is_renewed_once(self):
        self.connect_qonto()
        PlatformConnection.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        invoice = self.draft()
        self.client.force_login(self.staff)
        self.assertEqual(self.action(invoice, "issue").status_code, 200)
        self.assertEqual(self.qonto.refresh_count, 1)
        connection = PlatformConnection.objects.get()
        self.assertGreater(connection.expires_at, timezone.now())
        self.assertNotEqual(decrypt(connection.refresh_token), "renouvellement-initial")

    def test_refused_renewal_asks_to_reconnect(self):
        self.connect_qonto()
        PlatformConnection.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        self.qonto.fail[("POST", "/oauth2/token")] = PlatformError("invalid_grant", status=400)
        self.client.force_login(self.staff)
        response = self.action(self.draft(), "issue")
        self.assertEqual(response.status_code, 400)
        self.assertIn("reconnectez Qonto", response.json()["detail"])

    def test_iban_is_checked_and_normalized(self):
        self.connect_qonto()
        self.client.force_login(self.staff)
        url = reverse("gestionara-invoicing-settings")
        # Wrong check digits (two digits swapped)
        response = self.client.patch(url, {"iban": "FR7630006000011234567890198"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("iban", response.json())
        response = self.client.patch(url, {"iban": "fr76 3000 6000 0112 3456 7890 189"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(InvoicingSettings.load().iban, IBAN)

    def test_issue_needs_an_iban(self):
        self.connect_qonto()
        InvoicingSettings.objects.update(iban="")
        self.client.force_login(self.staff)
        response = self.action(self.draft(), "issue")
        self.assertEqual(response.status_code, 400)
        self.assertIn("IBAN", response.json()["detail"])

    def test_disconnect_forgets_tokens(self):
        self.connect_qonto()
        self.client.force_login(self.staff)
        self.client.delete(reverse("gestionara-invoicing-connector", args=["qonto"]))
        self.assertFalse(PlatformConnection.objects.exists())
        self.assertEqual(InvoicingSettings.load().connector, "")

class InvoiceTests(InvoicingTestCase):
    def setUp(self):
        super().setUp()
        self.connect_qonto()
        self.client.force_login(self.staff)

    def test_create_and_edit_a_draft(self):
        response = self.client.post(reverse("gestionara-invoicing-invoices"), {
            "customer": self.customer.pk,
            "lines": [{"title": "Nuitée", "quantity": "3", "unit": "nuit", "unit_price": "75.50", "vat_rate": "10"}],
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["totals"], {"total_ht": "226.50", "total_vat": "22.65", "total_ttc": "249.15"})

        invoice_id = response.json()["id"]
        response = self.client.patch(reverse("gestionara-invoicing-invoice", args=[invoice_id]), {
            "lines": [{"title": "Nuitée", "quantity": "-1", "unit_price": "75.50", "vat_rate": "10"}],
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_issue_creates_client_and_invoice_then_sends_it(self):
        invoice = self.draft()
        response = self.action(invoice, "issue")
        self.assertEqual(response.status_code, 200, response.json())
        data = response.json()
        self.assertEqual((data["status"], data["number"], data["einvoice_sent"]), ("issued", "F-2026-001", True))

        client = self.qonto.body("POST", "/v2/clients")
        self.assertEqual((client["kind"], client["name"], client["tax_identification_number"]), ("company", "Agence Soleil", "123456789"))
        body = self.qonto.body("POST", "/v2/client_invoices")
        self.assertEqual(body["payment_methods"], {"iban": IBAN})
        self.assertEqual(body["items"][0]["quantity"], "2")
        self.assertEqual(body["items"][0]["unit_price"], {"value": "80", "currency": "EUR"})
        self.assertEqual(body["items"][0]["vat_rate"], "0.1")
        self.assertEqual(body["due_date"], (date.fromisoformat(body["issue_date"]) + timedelta(days=30)).isoformat())
        self.assertIn(("POST", "/v2/client_invoices/facture-1/send_by_einvoice"), self.qonto.paths())

        # An issued invoice can no longer be edited
        response = self.client.delete(reverse("gestionara-invoicing-invoice", args=[invoice.pk]))
        self.assertEqual(response.status_code, 400)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.remote_ids, {"qonto": "client-1"})

    def test_unreachable_customer_gets_an_invoice_without_transmission(self):
        self.qonto.client_reachable = False
        response = self.action(self.draft(), "issue")
        self.assertEqual(response.json()["status"], "issued")
        self.assertFalse(response.json()["einvoice_sent"])
        self.assertNotIn(("POST", "/v2/client_invoices/facture-1/send_by_einvoice"), self.qonto.paths())

    def test_failed_transmission_can_be_retried_without_duplicate(self):
        invoice = self.draft()
        self.qonto.fail[("POST", "/v2/client_invoices/facture-1/send_by_einvoice")] = PlatformError("Indisponible", status=503)
        response = self.action(invoice, "issue")
        self.assertEqual(response.status_code, 400)
        invoice.refresh_from_db()
        self.assertEqual((invoice.remote_id, invoice.sync_error), ("facture-1", "Indisponible"))

        del self.qonto.fail[("POST", "/v2/client_invoices/facture-1/send_by_einvoice")]
        response = self.action(invoice, "issue")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["einvoice_sent"])
        self.assertEqual(self.qonto.paths().count(("POST", "/v2/client_invoices")), 1)

    def test_vat_exempt_company_issues_without_vat(self):
        InvoicingSettings.objects.update(vat_exempt=True)
        response = self.action(self.draft(), "issue")
        self.assertEqual(response.status_code, 400)
        self.assertIn("franchise", response.json()["detail"])

        response = self.action(self.draft(vat_rate="0"), "issue")
        self.assertEqual(response.status_code, 200)
        body = self.qonto.body("POST", "/v2/client_invoices")
        self.assertEqual((body["items"][0]["vat_rate"], body["items"][0]["vat_exemption_reason"]), ("0", "S293B"))
        self.assertIn("293 B", body["footer"])

    def test_issue_needs_a_connected_platform(self):
        PlatformConnection.objects.all().delete()
        response = self.action(self.draft(), "issue")
        self.assertEqual(response.status_code, 400)
        self.assertIn("pas connecté", response.json()["detail"])

    def test_refresh_reads_lifecycle_and_document(self):
        invoice = self.draft()
        self.action(invoice, "issue")
        data = self.action(invoice, "refresh").json()
        self.assertEqual(data["last_event"]["label"], "Refusée")
        self.assertTrue(data["last_event"]["problem"])
        self.assertEqual(data["last_event"]["reason"], "Commande inconnue")
        self.assertTrue(data["has_document"])
        response = self.client.get(reverse("gestionara-invoicing-invoice-document", args=[invoice.pk]))
        self.assertEqual(response.json()["url"], "https://fichiers.qonto.example/piece.pdf")

    def test_mark_paid_and_cancel_rules(self):
        invoice = self.draft()
        self.action(invoice, "issue")
        # Sent to the customer: cancel through a credit note
        response = self.action(invoice, "cancel")
        self.assertEqual(response.status_code, 400)
        self.assertIn("avoir", response.json()["detail"])

        response = self.action(invoice, "paid", {"paid_at": (timezone.localdate() + timedelta(days=1)).isoformat()})
        self.assertEqual(response.status_code, 400)
        response = self.action(invoice, "paid")
        self.assertEqual(response.json()["status"], "paid")

    def test_credit_note_reverses_the_invoice(self):
        invoice = self.draft()
        self.action(invoice, "issue")
        self.assertEqual(self.action(invoice, "credit-note").status_code, 400)
        response = self.action(invoice, "credit-note", {"reason": "Séjour annulé"})
        self.assertEqual(response.status_code, 201)
        note = response.json()
        self.assertEqual(note["totals"]["total_ttc"], "-176.00")

        response = self.action(Invoice.objects.get(pk=note["id"]), "issue")
        self.assertEqual(response.status_code, 200, response.json())
        body = self.qonto.body("POST", "/v2/credit_notes")
        self.assertEqual((body["invoice_id"], body["reason"], body["items"][0]["quantity"]), ("facture-1", "Séjour annulé", "-2"))

        # A second full credit note would exceed the invoice
        second = self.action(invoice, "credit-note", {"reason": "Doublon"}).json()
        response = self.action(Invoice.objects.get(pk=second["id"]), "issue")
        self.assertEqual(response.status_code, 400)
        self.assertIn("dépasseraient", response.json()["detail"])

    def test_module_can_create_a_draft(self):
        invoice = create_draft_invoice(
            self.customer,
            [{"title": "Réservation 42", "quantity": "1", "unit": "forfait", "unit_price": "300", "vat_rate": "10"}],
            source_module="hebergement",
            source_ref="reservation-42",
        )
        self.assertEqual((invoice.status, invoice.source_ref, str(invoice.totals()["total_ttc"])), ("draft", "reservation-42", "330.00"))
        with self.assertRaises(InvoicingError):
            create_draft_invoice(self.customer, [{"title": "x", "quantity": 1, "unit_price": 1, "vat_rate": "7"}])

    def test_sync_refreshes_invoices_and_fetches_received_ones(self):
        invoice = self.draft()
        self.action(invoice, "issue")
        result = sync_all()
        self.assertEqual((result["refreshed"], result["received"]), (1, 2))
        invoice.refresh_from_db()
        self.assertEqual(invoice.last_event_code, 210)
        received = ReceivedInvoice.objects.get(remote_id="recue-1")
        self.assertEqual((received.supplier_name, received.total_amount), ("EDF", Decimal("84.20")))
        self.assertEqual(ReceivedInvoice.objects.get(remote_id="recue-2").total_amount, Decimal("39.99"))

        summary = self.client.get(reverse("gestionara-invoicing-summary")).json()
        self.assertEqual((summary["unpaid"], summary["unpaid_total"], summary["problems"], summary["received_to_pay"]), (1, "176.00", 1, 1))

class CustomerTests(InvoicingTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.staff)

    def test_french_company_needs_a_siren(self):
        response = self.client.post(reverse("gestionara-invoicing-customers"), {
            "kind": "company", "name": "SARL Test", "street_address": "2 rue", "zip_code": "75001", "city": "Paris",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("siren", response.json())

    def test_siren_and_vat_number_accept_spaces(self):
        response = self.client.post(reverse("gestionara-invoicing-customers"), {
            "kind": "company", "name": "SARL Test", "siren": "123 456 789", "vat_number": "fr 12 123456789",
            "street_address": "2 rue", "zip_code": "75001", "city": "Paris",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.json())
        self.assertEqual((response.json()["siren"], response.json()["vat_number"]), ("123456789", "FR12123456789"))
        response = self.client.post(reverse("gestionara-invoicing-customers"), {
            "kind": "company", "name": "SARL Test", "siren": "12345", "street_address": "2 rue", "zip_code": "75001", "city": "Paris",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_editing_a_customer_recreates_it_on_the_platform(self):
        self.customer.remote_ids = {"qonto": "client-1"}
        self.customer.save()
        response = self.client.patch(reverse("gestionara-invoicing-customer", args=[self.customer.pk]), {"city": "Rochefort"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.remote_ids, {})

    def test_customer_with_invoices_is_kept(self):
        self.draft()
        response = self.client.delete(reverse("gestionara-invoicing-customer", args=[self.customer.pk]))
        self.assertEqual(response.status_code, 400)

class HttpTests(TestCase):
    def http_error(self, code, body):
        return HTTPError("https://api.example", code, "Erreur", {}, io.BytesIO(json.dumps(body).encode()))

    @patch("voxeling_main.invoicing.http.time.sleep")
    @patch("voxeling_main.invoicing.http.urlopen")
    def test_too_many_requests_is_retried(self, urlopen, sleep):
        response = io.BytesIO(b'{"ok": true}')
        urlopen.side_effect = [self.http_error(429, {}), self.http_error(429, {}), response]
        self.assertEqual(http.request_json("GET", "https://api.example/v2/x"), {"ok": True})
        self.assertEqual(sleep.call_count, 2)

    @patch("voxeling_main.invoicing.http.urlopen")
    def test_platform_message_is_kept(self, urlopen):
        urlopen.side_effect = self.http_error(422, {"errors": [{"code": "invalid", "detail": "Le numéro de TVA est invalide"}]})
        with self.assertRaisesMessage(PlatformError, "Le numéro de TVA est invalide"):
            http.request_json("POST", "https://api.example/v2/x", json_body={})

class IssueLockTests(InvoicingTestCase):
    def setUp(self):
        super().setUp()
        self.connect_qonto()

    def test_two_requests_issue_the_draft_once(self):
        draft = self.draft()
        # Both requests read the draft before either has issued it
        first = Invoice.objects.get(pk=draft.pk)
        second = Invoice.objects.get(pk=draft.pk)
        services.issue_invoice(first)
        with self.assertRaisesMessage(InvoicingError, "Seul un brouillon peut être émis."):
            services.issue_invoice(second)
        self.assertEqual(self.qonto.paths().count(("POST", "/v2/client_invoices")), 1)

    def test_issue_waits_for_the_one_in_progress(self):
        cache.add(services.ISSUE_LOCK_KEY, 0, 60)
        self.addCleanup(cache.delete, services.ISSUE_LOCK_KEY)
        with self.assertRaisesMessage(InvoicingError, "déjà en cours d'émission"):
            services.issue_invoice(self.draft())
        self.assertNotIn(("POST", "/v2/client_invoices"), self.qonto.paths())
