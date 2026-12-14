"""
-> Gestionara - tests.py
-> TaskActive module: tests
-> Copyright (c) Voxeling. All rights reserved.
"""

import time
from datetime import date, timedelta
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from voxeling_main.blocks import BlockError, clean_blocks
from voxeling_main.models import InstalledModule
from voxeling_main.modules.sync import sync_modules
from .blocks import clean_liste_attente, clean_simulateur, display_liste_attente
from .models import RatePeriod, ThresholdPeriod, WaitlistEntry
from .signup import fresh_token, read_token
from .tasks import supprimer_inscriptions_confirmees_anciennes, supprimer_inscriptions_non_confirmees
from .views import csv_cell

User = get_user_model()
API = "/api/gestionara/modules/taskactive/"
SEND = "modules.taskactive.signup.EmailMessage.send"

# Run only when the module is installed:
#   GESTIONARA_MODULES=taskactive python manage.py test modules.taskactive

RATES_URL = "/taskactive/rates.json"


def create_rate_period(**overrides):
    values = {
        "activity": "BNC_SSI",
        "start_date": date(2026, 1, 1),
        "contribution_rate": 2560,
        "cfp_artisan": 30,
        "cfp_commercant": 10,
        "cfp_liberal": 20,
        "versement_liberatoire_rate": 220,
        "acre_exemption": 2500,
        "source": "https://www.economie.gouv.fr/",
    }
    values.update(overrides)
    return RatePeriod.objects.create(**values)


def create_threshold_period(**overrides):
    values = {
        "start_date": date(2026, 1, 1),
        "services_micro_ceiling": 8_360_000,
        "services_vat_base": 3_750_000,
        "services_vat_majore": 4_125_000,
        "vente_micro_ceiling": 20_310_000,
        "vente_vat_base": 8_500_000,
        "vente_vat_majore": 9_350_000,
    }
    values.update(overrides)
    return ThresholdPeriod.objects.create(**values)


class TaskActiveTestCase(TestCase):
    def setUp(self):
        sync_modules()
        # Rate limits are counted in the cache
        cache.clear()

    def enable(self):
        InstalledModule.objects.filter(name="taskactive").update(enabled=True)


class RatesJsonTests(TaskActiveTestCase):
    def test_disabled_module_has_no_rates(self):
        self.assertEqual(self.client.get(RATES_URL).status_code, 404)

    def test_public_without_account(self):
        self.enable()
        response = self.client.get(RATES_URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")

    def test_cached_one_hour(self):
        self.enable()
        cache_control = self.client.get(RATES_URL)["Cache-Control"]
        self.assertIn("public", cache_control)
        self.assertIn("max-age=3600", cache_control)

    def test_read_only(self):
        self.enable()
        self.assertEqual(self.client.post(RATES_URL).status_code, 405)

    def test_empty(self):
        self.enable()
        self.assertEqual(
            self.client.get(RATES_URL).json(),
            {"version": 1, "updatedAt": None, "ratePeriods": [], "thresholdPeriods": []},
        )

    def test_rate_period_matches_app_types(self):
        # Same shape as RatePeriod in the app (src/domain/types.ts)
        self.enable()
        create_rate_period()
        self.assertEqual(self.client.get(RATES_URL).json()["ratePeriods"], [{
            "country": "FR",
            "activity": "BNC_SSI",
            "startDate": "2026-01-01",
            "contributionRate": 2560,
            "cfpRates": {"ARTISAN": 30, "COMMERCANT": 10, "LIBERAL": 20},
            "versementLiberatoireRate": 220,
            "acreExemption": 2500,
            "source": "https://www.economie.gouv.fr/",
        }])

    def test_threshold_period_matches_app_types(self):
        # Same shape as ThresholdPeriod in the app (src/domain/types.ts)
        self.enable()
        create_threshold_period()
        self.assertEqual(self.client.get(RATES_URL).json()["thresholdPeriods"], [{
            "country": "FR",
            "startDate": "2026-01-01",
            "thresholds": {
                "SERVICES": {"microCeiling": 8_360_000, "vatBase": 3_750_000, "vatMajore": 4_125_000},
                "VENTE": {"microCeiling": 20_310_000, "vatBase": 8_500_000, "vatMajore": 9_350_000},
            },
            "source": "",
        }])

    def test_periods_sorted(self):
        self.enable()
        create_rate_period(start_date=date(2026, 7, 1))
        create_rate_period(activity="BIC_VENTE", contribution_rate=1230)
        create_rate_period()
        periods = self.client.get(RATES_URL).json()["ratePeriods"]
        self.assertEqual(
            [(period["activity"], period["startDate"]) for period in periods],
            [("BIC_VENTE", "2026-01-01"), ("BNC_SSI", "2026-01-01"), ("BNC_SSI", "2026-07-01")],
        )

    def test_updated_at_is_latest_change(self):
        self.enable()
        create_rate_period()
        threshold = create_threshold_period()
        updated_at = self.client.get(RATES_URL).json()["updatedAt"]
        self.assertEqual(updated_at, threshold.updated_at.isoformat())


class ModelRulesTests(TaskActiveTestCase):
    def test_one_period_per_activity_and_date(self):
        create_rate_period()
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_rate_period()

    def test_same_date_allowed_in_another_country(self):
        # Only "FR" is offered today; the database already accepts a future country
        create_rate_period()
        create_rate_period(country="BE")
        create_threshold_period()
        create_threshold_period(country="BE")
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_threshold_period()

    def test_rate_above_100_percent_refused(self):
        # 25.6 typed as 256000 instead of 2560
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_rate_period(contribution_rate=256_000)

    def test_vat_majore_must_be_above_base(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_threshold_period(services_vat_majore=3_750_000)

    def test_waitlist_email_normalized_and_unique(self):
        entry = WaitlistEntry.objects.create(email=" Jean@Mail.fr ", consent_at=timezone.now())
        self.assertEqual(entry.email, "jean@mail.fr")
        with self.assertRaises(IntegrityError), transaction.atomic():
            WaitlistEntry.objects.create(email="JEAN@mail.fr", consent_at=timezone.now())

    def test_waitlist_tokens_are_unique_and_long(self):
        first = WaitlistEntry.objects.create(email="a@mail.fr", consent_at=timezone.now())
        second = WaitlistEntry.objects.create(email="b@mail.fr", consent_at=timezone.now())
        self.assertNotEqual(first.token, second.token)
        self.assertGreaterEqual(len(first.token), 40)


class BlockTests(TaskActiveTestCase):
    def test_waitlist_defaults_match_front(self):
        # Same values as create() in front/blocks.ts
        self.assertEqual(
            clean_liste_attente({"titre": "Soyez prévenu de la sortie de TaskActive", "bouton": "M'inscrire"}),
            {"titre": "Soyez prévenu de la sortie de TaskActive", "bouton": "M'inscrire"},
        )

    def test_waitlist_keeps_known_fields_only(self):
        cleaned = clean_liste_attente({"titre": "  Bientôt  ", "bouton": "Go", "script": "<script>"})
        self.assertEqual(cleaned, {"titre": "Bientôt", "bouton": "Go"})

    def test_waitlist_refuses_bad_texts(self):
        for data in ({"titre": ""}, {"titre": "   "}, {"titre": 12}, {"titre": "x" * 121}, {"bouton": "x" * 41}):
            with self.subTest(data=data), self.assertRaises(BlockError):
                clean_liste_attente(data)

    def test_waitlist_display_adds_fresh_token(self):
        data = display_liste_attente({"titre": "T", "bouton": "B"})
        self.assertIsNotNone(read_token(data["started"]))

    def test_simulator_defaults_match_front(self):
        data = {"titre": "Combien gagnez-vous vraiment ?", "activite": "BNC_SSI", "taux_horaire": 45}
        self.assertEqual(clean_simulateur(data), data)

    def test_simulator_refuses_bad_settings(self):
        for data in ({"activite": "PIRATE"}, {"taux_horaire": 0}, {"taux_horaire": 2001},
                     {"taux_horaire": "45"}, {"taux_horaire": True}):
            with self.subTest(data=data), self.assertRaises(BlockError):
                clean_simulateur(data)

    def test_blocks_in_a_page(self):
        self.enable()
        blocks = clean_blocks([
            {"id": "a", "type": "taskactive.liste_attente", "data": {"titre": "T", "bouton": "B", "x": 1}},
            {"id": "b", "type": "taskactive.simulateur", "data": {}},
        ])
        self.assertEqual(blocks[0]["data"], {"titre": "T", "bouton": "B"})
        self.assertEqual(blocks[1]["data"]["activite"], "BNC_SSI")


class SignupTests(TaskActiveTestCase):
    def setUp(self):
        super().setUp()
        self.enable()

    def post(self, **overrides):
        data = {
            # Displayed 10 seconds ago: a person, not a robot
            "started": fresh_token(now=time.time() - 10),
            "website": "",
            "email": "Jean@Mail.fr",
            "consent": "on",
        }
        data.update(overrides)
        return self.client.post("/taskactive/inscription/", data)

    def test_signup_saves_and_sends_confirmation(self):
        with patch(SEND) as send:
            response = self.post()
        self.assertRedirects(response, "/taskactive/inscription/merci/")
        entry = WaitlistEntry.objects.get()
        self.assertEqual(entry.email, "jean@mail.fr")
        self.assertIsNotNone(entry.consent_at)
        self.assertFalse(entry.is_confirmed)
        send.assert_called_once()

    def test_email_contains_confirmation_and_unsubscribe_links(self):
        sent = []
        with patch(SEND, autospec=True, side_effect=lambda message, **kwargs: sent.append(message)):
            self.post()
        token = WaitlistEntry.objects.get().token
        self.assertEqual(sent[0].to, ["jean@mail.fr"])
        self.assertIn(f"/taskactive/confirmation/{token}/", sent[0].body)
        self.assertIn(f"/taskactive/desinscription/{token}/", sent[0].body)

    def test_honeypot_saves_nothing(self):
        with patch(SEND) as send:
            response = self.post(website="https://spam.example")
        self.assertRedirects(response, "/taskactive/inscription/merci/")
        self.assertFalse(WaitlistEntry.objects.exists())
        send.assert_not_called()

    def test_too_fast_saves_nothing(self):
        with patch(SEND) as send:
            self.post(started=fresh_token())
        self.assertFalse(WaitlistEntry.objects.exists())
        send.assert_not_called()

    def test_missing_or_forged_token(self):
        for token in ("", "faux", fresh_token(now=time.time() - 10) + "x"):
            with self.subTest(token=token):
                self.assertEqual(self.post(started=token).status_code, 400)
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_expired_token(self):
        # Page displayed (token signed) two days ago
        two_days_ago = time.time() - 2 * 24 * 60 * 60
        with patch("django.core.signing.time.time", return_value=two_days_ago):
            token = fresh_token(now=two_days_ago)
        self.assertEqual(self.post(started=token).status_code, 400)
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_consent_required(self):
        response = self.post(consent="")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_invalid_email(self):
        for email in ("pas-une-adresse", "", "a@" + "b" * 260 + ".fr"):
            with self.subTest(email=email):
                self.assertEqual(self.post(email=email).status_code, 400)
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_confirmed_address_not_revealed_nor_mailed_again(self):
        WaitlistEntry.objects.create(email="jean@mail.fr", consent_at=timezone.now(), confirmed_at=timezone.now())
        with patch(SEND) as send:
            response = self.post()
        self.assertRedirects(response, "/taskactive/inscription/merci/")
        self.assertEqual(WaitlistEntry.objects.count(), 1)
        send.assert_not_called()

    def test_unconfirmed_address_gets_a_new_email(self):
        WaitlistEntry.objects.create(email="jean@mail.fr", consent_at=timezone.now())
        with patch(SEND) as send:
            self.post()
        self.assertEqual(WaitlistEntry.objects.count(), 1)
        send.assert_called_once()

    def test_smtp_failure_keeps_nothing(self):
        with patch(SEND, side_effect=SMTPException("SMTP indisponible")):
            response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_rate_limited(self):
        with patch(SEND):
            for index in range(5):
                self.post(email=f"personne{index}@mail.fr")
            response = self.post(email="encore@mail.fr")
        self.assertEqual(response.status_code, 429)
        self.assertEqual(WaitlistEntry.objects.count(), 5)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/taskactive/inscription/").status_code, 405)

    def test_thanks_page_not_indexed(self):
        response = self.client.get("/taskactive/inscription/merci/")
        self.assertContains(response, "noindex")


class ConfirmationTests(TaskActiveTestCase):
    def setUp(self):
        super().setUp()
        self.enable()
        self.entry = WaitlistEntry.objects.create(email="jean@mail.fr", consent_at=timezone.now())

    def test_opening_the_link_does_not_confirm(self):
        # Mail scanners open links: confirming takes a click on the button
        response = self.client.get(f"/taskactive/confirmation/{self.entry.token}/")
        self.assertContains(response, "Confirmer mon inscription")
        self.entry.refresh_from_db()
        self.assertFalse(self.entry.is_confirmed)

    def test_button_confirms(self):
        self.client.post(f"/taskactive/confirmation/{self.entry.token}/")
        self.entry.refresh_from_db()
        self.assertTrue(self.entry.is_confirmed)

    def test_unknown_token(self):
        self.assertEqual(self.client.get("/taskactive/confirmation/inconnu/").status_code, 404)
        self.assertEqual(self.client.post("/taskactive/desinscription/inconnu/").status_code, 404)

    def test_unsubscribe_deletes_the_address(self):
        response = self.client.get(f"/taskactive/desinscription/{self.entry.token}/")
        self.assertContains(response, "Me désinscrire")
        self.assertTrue(WaitlistEntry.objects.exists())
        self.client.post(f"/taskactive/desinscription/{self.entry.token}/")
        self.assertFalse(WaitlistEntry.objects.exists())

    def test_disabled_module(self):
        InstalledModule.objects.filter(name="taskactive").update(enabled=False)
        self.assertEqual(self.client.get(f"/taskactive/confirmation/{self.entry.token}/").status_code, 404)


class CleanupTaskTests(TaskActiveTestCase):
    def test_deletes_old_unconfirmed_only(self):
        old = timezone.now() - timedelta(days=8)
        WaitlistEntry.objects.create(email="vieux@mail.fr", consent_at=old)
        WaitlistEntry.objects.create(email="recent@mail.fr", consent_at=timezone.now())
        WaitlistEntry.objects.create(email="confirme@mail.fr", consent_at=old, confirmed_at=old)
        WaitlistEntry.objects.filter(email__in=["vieux@mail.fr", "confirme@mail.fr"]).update(created_at=old)
        supprimer_inscriptions_non_confirmees()
        self.assertEqual(
            sorted(WaitlistEntry.objects.values_list("email", flat=True)),
            ["confirme@mail.fr", "recent@mail.fr"],
        )

    def test_deletes_confirmed_after_six_months_only(self):
        now = timezone.now()
        WaitlistEntry.objects.create(email="ancien@mail.fr", consent_at=now, confirmed_at=now - timedelta(days=184))
        WaitlistEntry.objects.create(email="recent@mail.fr", consent_at=now, confirmed_at=now - timedelta(days=182))
        WaitlistEntry.objects.create(email="attente@mail.fr", consent_at=now)
        supprimer_inscriptions_confirmees_anciennes()
        self.assertEqual(
            sorted(WaitlistEntry.objects.values_list("email", flat=True)),
            ["attente@mail.fr", "recent@mail.fr"],
        )


class BackOfficeTests(TaskActiveTestCase):
    def setUp(self):
        super().setUp()
        self.enable()
        self.client = APIClient()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)
        self.employee = User.objects.create_user("employe", "employe@example.com", "Mdp-solide-123")
        self.employee.groups.add(Group.objects.get_or_create(name="Employee")[0])

    def rate_payload(self, **overrides):
        payload = {
            "activity": "BNC_SSI", "start_date": "2026-01-01", "contribution_rate": 2560,
            "cfp_artisan": 30, "cfp_commercant": 10, "cfp_liberal": 20,
            "versement_liberatoire_rate": 220, "acre_exemption": 2500, "source": "https://www.urssaf.fr/",
        }
        payload.update(overrides)
        return payload

    def threshold_payload(self, **overrides):
        payload = {
            "start_date": "2026-01-01",
            "services_micro_ceiling": 8_360_000, "services_vat_base": 3_750_000, "services_vat_majore": 4_125_000,
            "vente_micro_ceiling": 20_310_000, "vente_vat_base": 8_500_000, "vente_vat_majore": 9_350_000,
        }
        payload.update(overrides)
        return payload

    def test_anonymous_and_employees_without_permission_refused(self):
        for path in ("taux/", "seuils/", "liste-attente/", "liste-attente/export/", "resume/"):
            with self.subTest(path=path):
                self.client.logout()
                self.assertIn(self.client.get(API + path).status_code, (401, 403))
                self.client.force_login(self.employee)
                self.assertEqual(self.client.get(API + path).status_code, 403)

    def test_staff_manages_rates(self):
        self.client.force_login(self.staff)
        response = self.client.post(API + "taux/", self.rate_payload(), format="json")
        self.assertEqual(response.status_code, 201)
        period_id = response.data["id"]
        response = self.client.patch(API + f"taux/{period_id}/", {"contribution_rate": 2610}, format="json")
        self.assertEqual(response.data["contribution_rate"], 2610)
        self.assertEqual(self.client.get(RATES_URL).json()["ratePeriods"][0]["contributionRate"], 2610)
        self.assertEqual(self.client.delete(API + f"taux/{period_id}/").status_code, 204)
        self.assertFalse(RatePeriod.objects.exists())

    def test_rate_errors_are_readable(self):
        self.client.force_login(self.staff)
        response = self.client.post(API + "taux/", self.rate_payload(contribution_rate=256_000), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("100 %", str(response.data))
        self.client.post(API + "taux/", self.rate_payload(), format="json")
        response = self.client.post(API + "taux/", self.rate_payload(), format="json")
        self.assertIn("existe déjà", str(response.data))
        response = self.client.post(API + "taux/", self.rate_payload(start_date="2027-01-01", source="http://x.fr"), format="json")
        self.assertIn("https://", str(response.data))

    def test_staff_manages_thresholds(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(API + "seuils/", self.threshold_payload(), format="json").status_code, 201)
        response = self.client.post(API + "seuils/", self.threshold_payload(), format="json")
        self.assertIn("existe déjà", str(response.data))
        response = self.client.post(
            API + "seuils/", self.threshold_payload(start_date="2029-01-01", services_vat_majore=3_000_000), format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("seuil de TVA majoré", str(response.data))

    def test_waitlist_list_delete_and_export(self):
        WaitlistEntry.objects.create(email="=cmd@mail.fr", consent_at=timezone.now(), confirmed_at=timezone.now())
        pending = WaitlistEntry.objects.create(email="attente@mail.fr", consent_at=timezone.now())
        self.client.force_login(self.staff)
        self.assertEqual(len(self.client.get(API + "liste-attente/").data), 2)
        self.assertEqual(self.client.get(API + "resume/").data, {"confirmes": 1, "en_attente": 1})

        export = self.client.get(API + "liste-attente/export/")
        content = export.content.decode("utf-8-sig")
        self.assertEqual(export["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("'=cmd@mail.fr", content)
        self.assertNotIn("attente@mail.fr", content)

        self.assertEqual(self.client.delete(API + f"liste-attente/{pending.id}/").status_code, 204)
        self.assertEqual(WaitlistEntry.objects.count(), 1)

    def test_csv_cell(self):
        self.assertEqual(csv_cell("jean@mail.fr"), "jean@mail.fr")
        for dangerous in ("=1+1", "+1", "-1", "@SUM"):
            self.assertTrue(csv_cell(dangerous).startswith("'"))
