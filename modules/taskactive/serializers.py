"""
-> Gestionara - serializers.py
-> TaskActive module: serializers
-> Copyright (c) Voxeling. All rights reserved.
"""

from rest_framework import serializers

from .models import RatePeriod, ThresholdPeriod, WaitlistEntry

# Public serializers for rates.json.
# Field names in camelCase: the TaskActive app reads them with its TypeScript types
# (RatePeriod and ThresholdPeriod in src/domain/types.ts). Renaming one breaks the app.


class RatePeriodPublicSerializer(serializers.ModelSerializer):
    startDate = serializers.DateField(source="start_date")
    contributionRate = serializers.IntegerField(source="contribution_rate")
    cfpRates = serializers.SerializerMethodField()
    versementLiberatoireRate = serializers.IntegerField(source="versement_liberatoire_rate")
    acreExemption = serializers.IntegerField(source="acre_exemption")

    class Meta:
        model = RatePeriod
        fields = (
            "country",
            "activity",
            "startDate",
            "contributionRate",
            "cfpRates",
            "versementLiberatoireRate",
            "acreExemption",
            "source",
        )

    def get_cfpRates(self, period):
        # Keys: the Status type of the app
        return {
            "ARTISAN": period.cfp_artisan,
            "COMMERCANT": period.cfp_commercant,
            "LIBERAL": period.cfp_liberal,
        }


class ThresholdPeriodPublicSerializer(serializers.ModelSerializer):
    startDate = serializers.DateField(source="start_date")
    thresholds = serializers.SerializerMethodField()

    class Meta:
        model = ThresholdPeriod
        fields = ("country", "startDate", "thresholds", "source")

    def get_thresholds(self, period):
        # Keys: the ThresholdCategory type of the app
        return {
            "SERVICES": {
                "microCeiling": period.services_micro_ceiling,
                "vatBase": period.services_vat_base,
                "vatMajore": period.services_vat_majore,
            },
            "VENTE": {
                "microCeiling": period.vente_micro_ceiling,
                "vatBase": period.vente_vat_base,
                "vatMajore": period.vente_vat_majore,
            },
        }


# Back office serializers (Gestionara screens): field names as in the models.

RATE_FIELDS = (
    "contribution_rate",
    "cfp_artisan",
    "cfp_commercant",
    "cfp_liberal",
    "versement_liberatoire_rate",
    "acre_exemption",
)

THRESHOLD_FIELDS = (
    "services_micro_ceiling",
    "services_vat_base",
    "services_vat_majore",
    "vente_micro_ceiling",
    "vente_vat_base",
    "vente_vat_majore",
)


def validate_source(source):
    source = source.strip()
    if source and not source.startswith("https://"):
        raise serializers.ValidationError("La source doit être une adresse qui commence par https://.")
    return source


class RatePeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = RatePeriod
        fields = ("id", "country", "activity", "start_date", *RATE_FIELDS, "source", "updated_at")
        read_only_fields = ("updated_at",)
        # Uniqueness checked in validate(), with a readable message
        validators = []
        extra_kwargs = {
            field: {"error_messages": {
                "max_value": "Un taux ne peut pas dépasser 100 %%.",
                "min_value": "Un taux ne peut pas être négatif.",
            }}
            for field in RATE_FIELDS
        }

    def validate_source(self, source):
        return validate_source(source)

    def validate(self, attrs):
        country = attrs.get("country", getattr(self.instance, "country", "FR"))
        activity = attrs.get("activity", getattr(self.instance, "activity", None))
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        duplicates = RatePeriod.objects.filter(country=country, activity=activity, start_date=start_date)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("Une période existe déjà pour cette activité à cette date.")
        return attrs


class ThresholdPeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThresholdPeriod
        fields = ("id", "country", "start_date", *THRESHOLD_FIELDS, "source", "updated_at")
        read_only_fields = ("updated_at",)
        # Uniqueness checked in validate(), with a readable message
        validators = []
        extra_kwargs = {
            **{
                field: {"error_messages": {"min_value": "Un seuil ne peut pas être négatif."}}
                for field in THRESHOLD_FIELDS
            },
        }

    def validate_source(self, source):
        return validate_source(source)

    def validate(self, attrs):
        def value(field):
            return attrs.get(field, getattr(self.instance, field, None))

        duplicates = ThresholdPeriod.objects.filter(country=value("country") or "FR", start_date=value("start_date"))
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("Une période de seuils existe déjà à cette date.")
        for category, label in (("services", "les services"), ("vente", "la vente")):
            if value(f"{category}_vat_majore") <= value(f"{category}_vat_base"):
                raise serializers.ValidationError(
                    f"Pour {label}, le seuil de TVA majoré doit être supérieur au seuil de TVA."
                )
        return attrs


class WaitlistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = WaitlistEntry
        fields = ("id", "email", "consent_at", "confirmed_at", "created_at")
        read_only_fields = fields
