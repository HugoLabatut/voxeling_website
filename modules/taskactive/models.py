"""
-> Gestionara - models.py
-> TaskActive module: contribution rates, thresholds and waitlist
-> Copyright (c) Voxeling. All rights reserved.
"""

import secrets

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import F, Q

# These models mirror the TypeScript types of the TaskActive app (src/domain/types.ts).
# Same units as the app, so rates.json needs no conversion:
#   - rates in basis points: 2560 = 25.6 %
#   - amounts in cents: 3_750_000 = 37 500 €
#   - dates as DateField, serialized as "YYYY-MM-DD"

BASIS_POINTS_MAX = 10_000  # 100 %


# Same values as COUNTRIES in the app. One country for now: the list grows with the European opening
COUNTRIES = [("FR", "France")]


def country_field():
    return models.CharField("pays", max_length=2, choices=COUNTRIES, default="FR")


def basis_points_field(label):
    return models.PositiveIntegerField(
        label,
        validators=[MaxValueValidator(BASIS_POINTS_MAX)],
        help_text="En points de base : 2560 = 25,6 %.",
    )


def cents_field(label):
    return models.PositiveBigIntegerField(label, help_text="En centimes : 3750000 = 37 500 €.")


class RatePeriod(models.Model):
    """Rates of one activity, valid from start_date until the next period of that activity."""

    # Same values as ACTIVITIES in the app
    ACTIVITIES = [
        ("BIC_VENTE", "Vente de marchandises (BIC)"),
        ("BIC_SERVICES", "Prestations commerciales et artisanales (BIC)"),
        ("BNC_SSI", "Libéral non réglementé (BNC, SSI)"),
        ("BNC_CIPAV", "Libéral réglementé (CIPAV)"),
    ]

    country = country_field()
    activity = models.CharField("activité", max_length=20, choices=ACTIVITIES)
    start_date = models.DateField("valable à partir du")
    contribution_rate = basis_points_field("cotisations")
    # CFP depends on the status, not on the activity
    cfp_artisan = basis_points_field("CFP artisan")
    cfp_commercant = basis_points_field("CFP commerçant")
    cfp_liberal = basis_points_field("CFP libéral")
    versement_liberatoire_rate = basis_points_field("versement libératoire")
    acre_exemption = basis_points_field("exonération ACRE")
    # The app cites its sources: one official page per period
    source = models.URLField("source", max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["country", "activity", "-start_date"]
        verbose_name = "période de taux"
        verbose_name_plural = "périodes de taux"
        constraints = [
            models.UniqueConstraint(fields=["country", "activity", "start_date"], name="taskactive_unique_rate_period"),
            models.CheckConstraint(
                condition=Q(contribution_rate__lte=BASIS_POINTS_MAX)
                & Q(cfp_artisan__lte=BASIS_POINTS_MAX)
                & Q(cfp_commercant__lte=BASIS_POINTS_MAX)
                & Q(cfp_liberal__lte=BASIS_POINTS_MAX)
                & Q(versement_liberatoire_rate__lte=BASIS_POINTS_MAX)
                & Q(acre_exemption__lte=BASIS_POINTS_MAX),
                name="taskactive_rates_at_most_100_percent",
            ),
        ]

    def __str__(self):
        return f"{self.get_activity_display()} à partir du {self.start_date:%d/%m/%Y}"


class ThresholdPeriod(models.Model):
    """Thresholds valid from start_date. Both categories in one row, so neither can be missing."""

    country = country_field()
    start_date = models.DateField("valable à partir du")
    # Services (BIC_SERVICES, BNC_SSI, BNC_CIPAV)
    services_micro_ceiling = cents_field("services : plafond micro")
    services_vat_base = cents_field("services : seuil de TVA")
    services_vat_majore = cents_field("services : seuil de TVA majoré")
    # Sale of goods (BIC_VENTE)
    vente_micro_ceiling = cents_field("vente : plafond micro")
    vente_vat_base = cents_field("vente : seuil de TVA")
    vente_vat_majore = cents_field("vente : seuil de TVA majoré")
    source = models.URLField("source", max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["country", "-start_date"]
        verbose_name = "période de seuils"
        verbose_name_plural = "périodes de seuils"
        constraints = [
            models.UniqueConstraint(fields=["country", "start_date"], name="taskactive_unique_threshold_period"),
            # The higher VAT threshold is always above the base threshold
            models.CheckConstraint(
                condition=Q(services_vat_majore__gt=F("services_vat_base"))
                & Q(vente_vat_majore__gt=F("vente_vat_base")),
                name="taskactive_vat_majore_above_base",
            ),
        ]

    def __str__(self):
        return f"Seuils à partir du {self.start_date:%d/%m/%Y}"

    def clean(self):
        # Same rule as the constraint, with a readable message for the form
        errors = {}
        if self.services_vat_majore is not None and self.services_vat_base is not None:
            if self.services_vat_majore <= self.services_vat_base:
                errors["services_vat_majore"] = "Le seuil majoré doit être supérieur au seuil de TVA."
        if self.vente_vat_majore is not None and self.vente_vat_base is not None:
            if self.vente_vat_majore <= self.vente_vat_base:
                errors["vente_vat_majore"] = "Le seuil majoré doit être supérieur au seuil de TVA."
        if errors:
            raise ValidationError(errors)


def new_token():
    return secrets.token_urlsafe(32)


class WaitlistEntry(models.Model):
    """One waitlist signup. Only what is needed: no name, no IP address."""

    email = models.EmailField("e-mail", unique=True)
    # Proof of consent (GDPR): when the unchecked box was ticked
    consent_at = models.DateTimeField("consentement le")
    # Double opt-in: the entry counts only once the link in the e-mail is opened
    confirmed_at = models.DateTimeField("confirmé le", null=True, blank=True)
    # Used in the confirmation link and the unsubscribe link
    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    created_at = models.DateTimeField("inscrit le", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "inscription à la liste d'attente"
        verbose_name_plural = "inscriptions à la liste d'attente"

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        # One address, one entry: "Jean@Mail.fr " and "jean@mail.fr" are the same person
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def is_confirmed(self):
        return self.confirmed_at is not None

    @classmethod
    def confirmed(cls):
        return cls.objects.filter(confirmed_at__isnull=False)
