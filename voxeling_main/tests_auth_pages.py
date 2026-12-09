"""
-> Gestionara - tests_auth_pages.py
-> Tests: login pages and theme folder
-> Copyright (c) Voxeling. All rights reserved.
"""

import shutil
import tempfile
from pathlib import Path

from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.template import engines
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import SiteStyle
from .tests import User

class AuthPagesTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)

    def test_login_page_has_its_own_layout(self):
        style = SiteStyle.load()
        style.site_name = "Gîte des Pins"
        style.save()
        response = self.client.get(reverse("gestionara-login"))
        self.assertTemplateUsed(response, "gestionara/auth_base.html")
        self.assertContains(response, 'class="auth-form"')
        self.assertContains(response, "gestionara/auth.css")
        self.assertContains(response, "Gîte des Pins")
        self.assertContains(response, 'autocomplete="current-password"')
        self.assertNotContains(response, "navbar")

    def test_login_keeps_next_and_shows_errors(self):
        response = self.client.get(reverse("gestionara-login") + "?next=/gestionara/content/")
        self.assertContains(response, 'name="next" value="/gestionara/content/"')

        response = self.client.post(reverse("gestionara-login"), {"username": "staff", "password": "mauvais"})
        self.assertContains(response, "Identifiant ou mot de passe incorrect.")
        self.assertContains(response, 'value="staff"')

        response = self.client.post(reverse("gestionara-login"), {"username": "staff", "password": "Mdp-solide-123", "next": "/gestionara/content/"})
        self.assertRedirects(response, "/gestionara/content/", fetch_redirect_response=False)

    def test_set_password_page(self):
        uid = urlsafe_base64_encode(force_bytes(self.staff.pk))
        token = default_token_generator.make_token(self.staff)
        response = self.client.get(reverse("gestionara-set-password", kwargs={"uidb64": uid, "token": token}), follow=True)
        self.assertTemplateUsed(response, "gestionara/set_password.html")
        self.assertContains(response, 'autocomplete="new-password"', count=2)

        response = self.client.get(reverse("gestionara-set-password", kwargs={"uidb64": uid, "token": "faux-jeton"}))
        self.assertContains(response, "Lien expiré")

class ThemeDirTests(TestCase):
    def test_theme_templates_and_static_files_come_first(self):
        theme = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, theme, ignore_errors=True)
        (theme / "templates" / "gestionara").mkdir(parents=True)
        (theme / "templates" / "gestionara" / "login.html").write_text(
            '{% extends "gestionara/auth_base.html" %}{% block content %}Connexion du client{% endblock %}'
        )
        templates = engines["django"].engine
        with override_settings(TEMPLATES=[{
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [theme / "templates", *templates.dirs],
            "APP_DIRS": True,
            "OPTIONS": {"context_processors": templates.context_processors},
        }]):
            response = self.client.get(reverse("gestionara-login"))
        self.assertContains(response, "Connexion du client")
        self.assertContains(response, 'class="auth-card"')

    def test_doctor_checks_theme_dir(self):
        from .management.commands.gestionara import ERROR, OK, WARNING, Command
        theme = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, theme, ignore_errors=True)
        command = Command()
        with override_settings(GESTIONARA_THEME_DIR=None):
            self.assertEqual(command.check_theme()[0][0], OK)
        with override_settings(GESTIONARA_THEME_DIR=theme / "absent"):
            self.assertEqual(command.check_theme()[0][0], ERROR)
        with override_settings(GESTIONARA_THEME_DIR=theme):
            self.assertEqual(command.check_theme()[0][0], WARNING)
            (theme / "static").mkdir()
            self.assertEqual(command.check_theme()[0][0], OK)
