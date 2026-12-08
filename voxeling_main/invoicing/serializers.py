import re
from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from ..models import Invoice, InvoiceCustomer, InvoiceLine, InvoicingSettings, ReceivedInvoice
from ..models import siren_validator, vat_number_validator
from .lifecycle import PROBLEM_CODES, event_label
from .services import MAX_LINES, UNITS

class InvoicingSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoicingSettings
        fields = ("connector", "iban", "vat_exempt", "default_due_days", "terms")

    def validate_iban(self, iban):
        # Espaces retirés, majuscules ; clé de contrôle vérifiée (modulo 97, ISO 13616)
        iban = re.sub(r"\s+", "", iban).upper()
        if not iban:
            return iban
        if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", iban):
            raise serializers.ValidationError("IBAN invalide : il commence par le code du pays, par exemple FR76.")
        if int("".join(str(int(char, 36)) for char in iban[4:] + iban[:4])) % 97 != 1:
            raise serializers.ValidationError("IBAN invalide : vérifiez qu'aucun caractère ne manque ou n'est inversé.")
        return iban

    def validate_default_due_days(self, days):
        # Délai légal maximal : 60 jours après la date d'émission
        if not 0 <= days <= 60:
            raise serializers.ValidationError("L'échéance va de 0 à 60 jours.")
        return days

    def validate_terms(self, terms):
        return terms.strip()

class InvoiceCustomerSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    invoice_count = serializers.SerializerMethodField()

    class Meta:
        model = InvoiceCustomer
        fields = (
            "id",
            "kind",
            "display_name",
            "name",
            "first_name",
            "last_name",
            "email",
            "siren",
            "vat_number",
            "street_address",
            "zip_code",
            "city",
            "country_code",
            "invoice_count",
            "created_at"
        )
        read_only_fields = ("created_at",)
        # Formats vérifiés après nettoyage des espaces (validate_siren, validate_vat_number)
        extra_kwargs = {"siren": {"validators": []}, "vat_number": {"validators": []}}

    def get_invoice_count(self, customer):
        return customer.invoices.count()

    def validate_vat_number(self, vat_number):
        vat_number = vat_number.replace(" ", "").upper()
        if vat_number:
            vat_number_validator(vat_number)
        return vat_number

    def validate_siren(self, siren):
        # « 123 456 789 » comme sur un extrait Kbis
        siren = siren.replace(" ", "")
        if siren:
            siren_validator(siren)
        return siren

    def validate_country_code(self, country_code):
        country_code = country_code.upper()
        if len(country_code) != 2 or not country_code.isalpha():
            raise serializers.ValidationError("Code pays sur deux lettres (FR, BE...).")
        return country_code

    def validate(self, data):
        kind = data.get("kind", getattr(self.instance, "kind", InvoiceCustomer.Kind.COMPANY))
        def value(field):
            return data.get(field, getattr(self.instance, field, "")).strip()
        if kind == InvoiceCustomer.Kind.COMPANY:
            if not value("name"):
                raise serializers.ValidationError({"name": "Le nom de l'entreprise est obligatoire."})
            if data.get("country_code", getattr(self.instance, "country_code", "FR")) == "FR" and not value("siren"):
                raise serializers.ValidationError({"siren": "Le SIREN d'une entreprise française est obligatoire sur ses factures."})
        elif not value("last_name"):
            raise serializers.ValidationError({"last_name": "Le nom du client est obligatoire."})
        return data

    def update(self, customer, validated_data):
        # Le client sera recréé sur la plateforme à la prochaine facture, avec ses nouvelles informations
        validated_data["remote_ids"] = {}
        return super().update(customer, validated_data)

class InvoiceLineSerializer(serializers.ModelSerializer):
    vat_rate = serializers.ChoiceField(choices=["0", "2.1", "5.5", "10", "20"])
    unit = serializers.ChoiceField(choices=UNITS, required=False, allow_blank=True)

    class Meta:
        model = InvoiceLine
        fields = ("title", "description", "quantity", "unit", "unit_price", "vat_rate")

    def to_representation(self, line):
        data = super().to_representation(line)
        data["vat_rate"] = format(line.vat_rate.normalize(), "f")
        data["total_ht"] = str(line.total_ht())
        return data

    def validate_title(self, title):
        title = title.strip()
        if not title:
            raise serializers.ValidationError("L'intitulé de la ligne est obligatoire.")
        return title

class InvoiceSerializer(serializers.ModelSerializer):
    lines = InvoiceLineSerializer(many=True)
    customer_name = serializers.CharField(source="customer.display_name", read_only=True)
    credited_number = serializers.CharField(source="credited_invoice.number", read_only=True, default="")
    totals = serializers.SerializerMethodField()
    last_event = serializers.SerializerMethodField()
    events = serializers.SerializerMethodField()
    has_document = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = (
            "id",
            "kind",
            "status",
            "customer",
            "customer_name",
            "credited_invoice",
            "credited_number",
            "reason",
            "issue_date",
            "due_date",
            "number",
            "connector",
            "einvoice_sent",
            "public_url",
            "has_document",
            "last_event",
            "events",
            "sync_error",
            "synced_at",
            "source_module",
            "source_ref",
            "totals",
            "lines",
            "created_at",
            "issued_at",
            "paid_at"
        )
        read_only_fields = (
            "kind", "status", "credited_invoice", "number", "connector", "einvoice_sent", "public_url",
            "sync_error", "synced_at", "source_module", "source_ref", "created_at", "issued_at", "paid_at"
        )

    def get_totals(self, invoice):
        return {key: str(value) for key, value in invoice.totals().items()}

    def get_has_document(self, invoice):
        return bool(invoice.attachment_id)

    def event(self, event):
        return {**event, "label": event_label(event["code"]), "problem": event["code"] in PROBLEM_CODES}

    def get_last_event(self, invoice):
        return self.event(invoice.lifecycle[-1]) if invoice.lifecycle else None

    def get_events(self, invoice):
        return [self.event(event) for event in invoice.lifecycle]

    def validate_lines(self, lines):
        if not lines:
            raise serializers.ValidationError("Une facture contient au moins une ligne.")
        if len(lines) > MAX_LINES:
            raise serializers.ValidationError(f"Une facture contient au plus {MAX_LINES} lignes.")
        credit_note = self.instance is not None and self.instance.kind == Invoice.Kind.CREDIT_NOTE
        for number, line in enumerate(lines, start=1):
            if credit_note and line["quantity"] >= 0:
                raise serializers.ValidationError(f"Ligne {number} : dans un avoir, la quantité est négative.")
            if not credit_note and line["quantity"] <= 0:
                raise serializers.ValidationError(f"Ligne {number} : la quantité doit être positive.")
            if line["unit_price"] < 0:
                raise serializers.ValidationError(f"Ligne {number} : le prix unitaire ne peut pas être négatif.")
        return lines

    def validate_reason(self, reason):
        return reason.strip()

    def validate(self, data):
        issue_date = data.get("issue_date", getattr(self.instance, "issue_date", None))
        due_date = data.get("due_date", getattr(self.instance, "due_date", None))
        if issue_date and due_date and due_date < issue_date:
            raise serializers.ValidationError({"due_date": "L'échéance ne peut pas précéder la date d'émission."})
        return data

    def save_lines(self, invoice, lines):
        invoice.lines.all().delete()
        InvoiceLine.objects.bulk_create(
            InvoiceLine(invoice=invoice, position=index, **{**line, "vat_rate": Decimal(line["vat_rate"])})
            for index, line in enumerate(lines)
        )

    @transaction.atomic
    def create(self, validated_data):
        lines = validated_data.pop("lines")
        invoice = Invoice.objects.create(**validated_data)
        self.save_lines(invoice, lines)
        return invoice

    @transaction.atomic
    def update(self, invoice, validated_data):
        lines = validated_data.pop("lines", None)
        invoice = super().update(invoice, validated_data)
        if lines is not None:
            self.save_lines(invoice, lines)
        return invoice

class InvoiceListSerializer(InvoiceSerializer):
    class Meta(InvoiceSerializer.Meta):
        fields = (
            "id", "kind", "status", "customer", "customer_name", "credited_number", "issue_date", "due_date",
            "number", "einvoice_sent", "last_event", "sync_error", "source_module", "totals", "created_at"
        )

class ReceivedInvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReceivedInvoice
        fields = (
            "id", "supplier_name", "supplier_vat_number", "number", "total_amount", "currency",
            "issue_date", "due_date", "status", "is_einvoice", "attachment_id", "fetched_at"
        )
