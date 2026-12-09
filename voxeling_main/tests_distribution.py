"""
-> Gestionara - tests_distribution.py
-> Tests: new site installation and deployment
-> Copyright (c) Voxeling. All rights reserved.
"""

import importlib
import importlib.util
import io
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.urls import reverse
from django.utils import translation
from PIL import Image

from .models import Media, Page, SiteIdentity, SiteSettings, SiteStyle
from .tests import CmsTestCase, User

# Text specific to Voxeling's own site: never on a new installation
VOXELING_WORDS = ("Voxeling", "LABATUT", "132395757", "Montignac")

class DistributionTestCase(CmsTestCase):
    def setUp(self):
        super().setUp()
        # French URLs, whatever language a previous test left active
        translation.activate("fr")
        self.addCleanup(translation.deactivate)

class SiteIdentityApiTests(DistributionTestCase):
    def test_staff_edits_identity(self):
        self.client.force_login(self.staff)
        response = self.client.patch(reverse("gestionara-identity"), {
            "company_name": "  Gîte des Pins SARL ",
            "siren": "123 456 789",
            "vat_number": "fr 12 123456789",
            "host_url": "https://www.ovhcloud.com/",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        identity = SiteIdentity.load()
        self.assertEqual(identity.company_name, "Gîte des Pins SARL")
        self.assertEqual(identity.siren, "123456789")
        self.assertEqual(identity.vat_number, "FR12123456789")
        self.assertIn("adresse", response.json()["missing_legal_fields"])

    def test_invalid_values_are_refused(self):
        self.client.force_login(self.staff)
        url = reverse("gestionara-identity")
        self.assertEqual(self.client.patch(url, {"siren": "12345"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"host_url": "http://hebergeur.fr"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"email": "pas-un-mail"}, format="json").status_code, 400)

    def test_employee_reads_but_cannot_edit(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("gestionara-identity")).status_code, 200)
        response = self.client.patch(reverse("gestionara-identity"), {"company_name": "Autre"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_home_page_keeps_the_original_page(self):
        original = self.create_page(title="Bienvenue", slug="bienvenue")
        english = self.create_page(title="Welcome", slug="welcome", language="en", translation_of=original)
        self.client.force_login(self.staff)
        response = self.client.patch(reverse("gestionara-identity"), {"home_page": english.pk}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SiteIdentity.load().home_page, original)

class NeutralSiteTests(DistributionTestCase):
    def test_new_site_shows_nothing_from_voxeling(self):
        for name in ("index", "contact", "legal", "privacy", "plan"):
            html = self.client.get(reverse(name)).content.decode()
            for word in VOXELING_WORDS:
                self.assertNotIn(word, html, f"« {word} » sur la page {name}")

    def test_legal_notice_uses_the_identity(self):
        SiteIdentity.objects.update_or_create(pk=1, defaults={
            "company_name": "Gîte des Pins SARL",
            "siren": "123456789",
            "vat_exempt": True,
            "publisher": "Camille Martin",
            "host_name": "OVH SAS",
            "email": "contact@gite-des-pins.fr",
        })
        legal = self.client.get(reverse("legal")).content.decode()
        for text in ("Gîte des Pins SARL", "123456789", "art. 293 B du CGI", "Camille Martin", "OVH SAS"):
            self.assertIn(text, legal)
        privacy = self.client.get(reverse("privacy")).content.decode()
        self.assertIn("Gîte des Pins SARL est responsable du traitement", privacy)
        self.assertIn("mailto:contact@gite-des-pins.fr", privacy)

    def test_description_and_site_name_in_meta(self):
        SiteStyle.objects.update_or_create(pk=1, defaults={"site_name": "Gîte des Pins"})
        SiteIdentity.objects.update_or_create(pk=1, defaults={"description": "Trois chambres au calme"})
        html = self.client.get(reverse("contact")).content.decode()
        self.assertIn("<title>Gîte des Pins - ", html)
        self.assertIn('content="Trois chambres au calme"', html)

    def test_favicon_falls_back_to_the_logo(self):
        html = self.client.get(reverse("index")).content.decode()
        self.assertNotIn('rel="icon"', html)
        Path(self.media_root, "gestionara").mkdir()
        Image.new("RGB", (16, 16)).save(Path(self.media_root, "gestionara", "logo.png"))
        logo = Media.objects.create(file="gestionara/logo.png", alt="Logo")
        SiteStyle.objects.update_or_create(pk=1, defaults={"logo": logo})
        html = self.client.get(reverse("index")).content.decode()
        self.assertIn(f'<link rel="icon" href="{logo.file.url}">', html)

class HomePageTests(DistributionTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.create_page(title="Bienvenue au gîte", slug="bienvenue", status=Page.Status.PUBLISHED)
        SiteIdentity.objects.update_or_create(pk=1, defaults={"home_page": self.home})

    def test_chosen_page_is_the_home_page(self):
        html = self.client.get(reverse("index")).content.decode()
        self.assertIn("Bienvenue au gîte", html)

    def test_unpublished_home_page_falls_back(self):
        Page.objects.filter(pk=self.home.pk).update(status=Page.Status.DRAFT)
        html = self.client.get(reverse("index")).content.decode()
        self.assertNotIn("Bienvenue au gîte", html)
        self.assertIn(reverse("contact"), html)

    def test_translation_is_the_home_page_of_its_language(self):
        site_settings = SiteSettings.load()
        site_settings.languages = ["fr", "en"]
        site_settings.save()
        self.create_page(title="Welcome to the cottage", slug="welcome", language="en", translation_of=self.home, status=Page.Status.PUBLISHED)
        html = self.client.get("/en/").content.decode()
        self.assertIn("Welcome to the cottage", html)
        # The language switch leads to the home page, not the page URL
        self.assertIn('href="/"', html)

class VoxelingMigrationTests(DistributionTestCase):
    def keep_identity(self):
        migration = importlib.import_module("voxeling_main.migrations.0010_keep_voxeling_identity")
        migration.keep_voxeling_identity(apps, None)

    def test_existing_voxeling_site_keeps_its_identity_and_images(self):
        SiteStyle.objects.update_or_create(pk=1, defaults={"site_name": "Voxeling"})
        self.keep_identity()
        identity = SiteIdentity.load()
        self.assertEqual(identity.siren, "132395757")
        self.assertEqual(identity.missing_legal_fields(), [])
        style = SiteStyle.load()
        self.assertTrue(style.logo.file.name.endswith(".svg"))
        self.assertTrue(style.favicon.file.name.endswith(".png"))

    def test_voxeling_values_fit_the_fields(self):
        # PostgreSQL rejects text longer than the field (SQLite, used by tests, accepts it)
        migration = importlib.import_module("voxeling_main.migrations.0010_keep_voxeling_identity")
        for field, value in migration.VOXELING_IDENTITY.items():
            max_length = SiteIdentity._meta.get_field(field).max_length
            if max_length:
                self.assertLessEqual(len(value), max_length, field)

    def test_other_sites_stay_blank(self):
        SiteStyle.objects.update_or_create(pk=1, defaults={"site_name": "Gîte des Pins"})
        self.keep_identity()
        self.assertFalse(SiteIdentity.objects.exists())
        self.assertIsNone(SiteStyle.load().logo)

class GestionaraCommandTests(DistributionTestCase):
    def setUp(self):
        super().setUp()
        self.static_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.static_root, ignore_errors=True)

    def run_command(self, *args):
        output = io.StringIO()
        with override_settings(STATIC_ROOT=self.static_root):
            try:
                call_command("gestionara", *args, stdout=output)
            except CommandError as error:
                return output.getvalue(), error
        return output.getvalue(), None

    def test_install_prepares_the_site(self):
        Group.objects.all().delete()
        output, _ = self.run_command("install", "--site-name", "Gîte des Pins", "--no-input")
        self.assertEqual(set(Group.objects.values_list("name", flat=True)), {"Employee", "Reviewer", "Publisher"})
        self.assertEqual(SiteStyle.load().site_name, "Gîte des Pins")
        self.assertEqual(SiteIdentity.load().company_name, "Gîte des Pins")
        self.assertIn("createsuperuser", output)

    def test_doctor_reports_errors(self):
        with override_settings(ALLOWED_HOSTS=["localhost"], DEBUG=False):
            output, error = self.run_command("doctor")
        self.assertIsNotNone(error)
        self.assertIn("✗ ALLOWED_HOSTS", output)
        self.assertIn("✗ Aucun administrateur", output)
        self.assertIn("Mentions légales incomplètes", output)

    def test_doctor_passes_on_a_ready_site(self):
        User.objects.create_superuser("root", "root@example.com", "Mdp-solide-123")
        SiteStyle.objects.update_or_create(pk=1, defaults={"site_name": "Gîte des Pins"})
        Path(self.static_root, "style.css").write_text("")
        # Production settings (tests run without HTTPS or a mail server)
        production = override_settings(
            ALLOWED_HOSTS=["gite-des-pins.fr"],
            DEBUG=False,
            SECURE_HSTS_SECONDS=31536000,
            SESSION_COOKIE_SECURE=True,
            CSRF_COOKIE_SECURE=True,
            MAILERS={"default": {"BACKEND": "django.core.mail.backends.smtp.EmailBackend", "OPTIONS": {"host": "smtp.example.com"}}},
        )
        with production, \
                patch("pathlib.Path.exists", return_value=True):
            output, error = self.run_command("doctor")
        self.assertIsNone(error, output)
        self.assertIn("✓ Domaines : gite-des-pins.fr.", output)

class NewSiteScriptTests(DistributionTestCase):
    def load_script(self):
        path = Path(__file__).resolve().parent.parent / "deploy" / "new_site.py"
        spec = importlib.util.spec_from_file_location("new_site", path)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        return script

    def test_new_site_writes_env_and_configs(self):
        script = self.load_script()
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        script.BUILD = folder / "build"
        with patch("sys.stdout", io.StringIO()):
            script.main(["--domain", "www.Gite-des-Pins.fr", "--env", str(folder / ".env")])

        env = dict(line.split("=", 1) for line in (folder / ".env").read_text().splitlines() if "=" in line and not line.startswith("#"))
        self.assertEqual(env["ALLOWED_HOSTS"], "gite-des-pins.fr,www.gite-des-pins.fr")
        self.assertEqual(env["DB_NAME"], "gite_des_pins")
        self.assertEqual(env["DEBUG_STATE"], "false")
        self.assertGreaterEqual(len(env["DJANGO_SECRET_KEY"]), 50)
        self.assertEqual((folder / ".env").stat().st_mode & 0o777, 0o600)
        from cryptography.fernet import Fernet
        Fernet(env["GESTIONARA_ENCRYPTION_KEY"])

        nginx = (folder / "build" / "gite-des-pins" / "nginx.conf").read_text()
        self.assertIn("server_name gite-des-pins.fr www.gite-des-pins.fr;", nginx)
        self.assertIn("/run/gestionara-gite-des-pins/gunicorn.sock", nginx)
        self.assertNotIn("{{", (folder / "build" / "gite-des-pins" / "gunicorn.service").read_text())

        # An existing .env is never overwritten
        before = (folder / ".env").read_text()
        with patch("sys.stdout", io.StringIO()):
            script.main(["--domain", "autre.fr", "--site", "gite-des-pins", "--env", str(folder / ".env")])
        self.assertEqual((folder / ".env").read_text(), before)
