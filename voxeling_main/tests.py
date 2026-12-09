"""
-> Gestionara - tests.py
-> Tests: users, CMS, statistics, style, languages and modules
-> Copyright (c) Voxeling. All rights reserved.
"""

import base64
import time
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .forms import ClientContactForm, contact_token
from rest_framework.test import APIClient

User = get_user_model()

class GestionaraUsersApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.superuser = User.objects.create_superuser("root", "root@example.com", "Mdp-solide-123")
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)
        self.employee = User.objects.create_user("employe", "employe@example.com", "Mdp-solide-123")

    def user_url(self, user):
        return reverse("gestionara-update-user", kwargs={"user_id": user.pk})

    def test_staff_cannot_edit_superuser(self):
        self.client.force_login(self.staff)
        response = self.client.patch(self.user_url(self.superuser), {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 403)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)

    def test_staff_cannot_grant_staff_status(self):
        self.client.force_login(self.staff)
        response = self.client.patch(self.user_url(self.employee), {"is_staff": True}, format="json")
        self.assertEqual(response.status_code, 403)
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_staff)

    def test_staff_can_edit_employee_when_staff_status_unchanged(self):
        self.client.force_login(self.staff)
        response = self.client.patch(
            self.user_url(self.employee),
            {"first_name": "Camille", "is_staff": False, "is_active": True},
            format="json"
        )
        self.assertEqual(response.status_code, 200)

    def test_superuser_can_grant_staff_status(self):
        self.client.force_login(self.superuser)
        response = self.client.patch(self.user_url(self.employee), {"is_staff": True}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_cannot_lock_yourself_out(self):
        self.client.force_login(self.staff)
        for data in ({"is_active": False}, {"is_staff": False}):
            response = self.client.patch(self.user_url(self.staff), data, format="json")
            self.assertEqual(response.status_code, 400)
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.is_active and self.staff.is_staff)

    def test_email_must_stay_unique(self):
        self.client.force_login(self.staff)
        response = self.client.patch(self.user_url(self.employee), {"email": "STAFF@example.com"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_create_user_sends_https_link_and_adds_employee_group(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("gestionara-users"),
            {"username": "nouveau", "first_name": "", "last_name": "", "email": "nouveau@example.com"},
            format="json",
            HTTP_X_FORWARDED_PROTO="https"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["groups"], ["Employee"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("https://", mail.outbox[0].body)

    def test_create_user_requires_unique_email(self):
        self.client.force_login(self.staff)
        for email in ("", "EMPLOYE@example.com"):
            response = self.client.post(
                reverse("gestionara-users"),
                {"username": "nouveau", "email": email},
                format="json"
            )
            self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="nouveau").exists())

    def test_create_user_is_rolled_back_when_email_fails(self):
        self.client.force_login(self.staff)
        with patch("voxeling_main.views.send_mail", side_effect=SMTPException("SMTP indisponible")):
            response = self.client.post(
                reverse("gestionara-users"),
                {"username": "nouveau", "email": "nouveau@example.com"},
                format="json"
            )
        self.assertEqual(response.status_code, 503)
        self.assertFalse(User.objects.filter(username="nouveau").exists())

    def test_basic_auth_is_refused(self):
        credentials = base64.b64encode(b"staff:Mdp-solide-123").decode()
        response = self.client.get(reverse("gestionara-users"), HTTP_AUTHORIZATION=f"Basic {credentials}")
        self.assertEqual(response.status_code, 403)

class GestionaraLoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)

    def login(self, password):
        return self.client.post(reverse("gestionara-login"), {"username": "staff", "password": password})

    def test_login_is_locked_after_too_many_failures(self):
        for _ in range(5):
            self.assertEqual(self.login("mauvais").status_code, 200)

        response = self.login("Mdp-solide-123")
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_successful_login_resets_failures(self):
        for _ in range(4):
            self.login("mauvais")
        self.assertEqual(self.login("Mdp-solide-123").status_code, 302)
        self.client.logout()
        for _ in range(4):
            self.login("mauvais")
        self.assertEqual(self.login("Mdp-solide-123").status_code, 302)

    def test_admin_login_shares_the_lockout(self):
        for _ in range(5):
            self.client.post("/admin/login/", {"username": "staff", "password": "mauvais"})
        self.client.post("/admin/login/", {"username": "staff", "password": "Mdp-solide-123"})
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.login("Mdp-solide-123").status_code, 429)

    def test_lockout_does_not_block_the_owner_elsewhere(self):
        for _ in range(5):
            self.client.post(reverse("gestionara-login"), {"username": "staff", "password": "mauvais"}, HTTP_X_REAL_IP="203.0.113.7")
        response = self.client.post(reverse("gestionara-login"), {"username": "staff", "password": "Mdp-solide-123"}, HTTP_X_REAL_IP="198.51.100.2")
        self.assertEqual(response.status_code, 302)

    def test_many_usernames_from_one_ip_are_blocked(self):
        for number in range(20):
            self.client.post(reverse("gestionara-login"), {"username": f"inconnu{number}", "password": "mauvais"})
        self.assertEqual(self.login("Mdp-solide-123").status_code, 429)

import io
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image

from .models import Page, Media, MenuItem, SiteSettings

def image_file(name="photo.png", image_format="PNG"):
    buffer = io.BytesIO()
    Image.new("RGB", (40, 30), "blue").save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")

class CmsTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.media_root = tempfile.mkdtemp()
        self.media_settings = override_settings(MEDIA_ROOT=self.media_root)
        self.media_settings.enable()

        self.client = APIClient()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)
        self.employee = User.objects.create_user("employe", "employe@example.com", "Mdp-solide-123")
        self.employee.groups.add(Group.objects.get_or_create(name="Employee")[0])
        self.publisher = User.objects.create_user("publieur", "publieur@example.com", "Mdp-solide-123")
        self.publisher.groups.add(Group.objects.get_or_create(name="Employee")[0], Group.objects.get_or_create(name="Publisher")[0])

    def tearDown(self):
        self.media_settings.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)

    def enable_validation(self):
        site_settings = SiteSettings.load()
        site_settings.validation_enabled = True
        site_settings.save()

    def create_page(self, **fields):
        fields.setdefault("title", "Nos gîtes")
        fields.setdefault("slug", "nos-gites")
        return Page.objects.create(**fields)

    def set_status(self, page, target, **extra):
        return self.client.post(
            reverse("gestionara-page-status", kwargs={"page_id": page.pk}),
            {"status": target, **extra},
            format="json"
        )

class PageApiTests(CmsTestCase):
    def test_employee_creates_page_as_author(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-pages"), {"title": "Nos gîtes", "slug": "nos-gites"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "draft")
        self.assertEqual(Page.objects.get().author, self.employee)

    def test_reserved_slug_is_refused(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-pages"), {"title": "Contact", "slug": "contact"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_status_cannot_be_changed_through_patch(self):
        page = self.create_page()
        self.client.force_login(self.employee)
        self.client.patch(reverse("gestionara-page-detail", kwargs={"page_id": page.pk}), {"status": "published"}, format="json")
        page.refresh_from_db()
        self.assertEqual(page.status, Page.Status.DRAFT)

    def test_content_blocks_are_validated(self):
        page = self.create_page()
        self.client.force_login(self.employee)
        url = reverse("gestionara-page-detail", kwargs={"page_id": page.pk})

        for content in (
            [{"type": "script", "text": "alert(1)"}],
            [{"type": "button", "label": "Clic", "url": "javascript:alert(1)"}],
            [{"type": "image", "media": 999, "caption": ""}],
            [{"type": "heading", "level": 1, "text": "Titre"}],
        ):
            response = self.client.patch(url, {"content": content}, format="json")
            self.assertEqual(response.status_code, 400, content)

        response = self.client.patch(url, {"content": [
            {"id": "a", "type": "heading", "level": 2, "text": "  Bienvenue  ", "extra": "ignoré"},
            {"id": "b", "type": "button", "label": "Réserver", "url": "/contact/"}
        ]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["content"][0], {"id": "a", "type": "heading", "level": 2, "text": "Bienvenue"})

class WorkflowTests(CmsTestCase):
    def test_without_validation_employee_publishes(self):
        page = self.create_page()
        self.client.force_login(self.employee)
        response = self.set_status(page, "published")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_live"])

    def test_with_validation_employee_cannot_publish(self):
        self.enable_validation()
        page = self.create_page(author=self.employee)
        self.client.force_login(self.employee)

        self.assertEqual(self.set_status(page, "published").status_code, 400)
        self.assertEqual(self.set_status(page, "review").status_code, 200)

        self.client.force_login(self.publisher)
        self.assertEqual(self.set_status(page, "published").status_code, 200)

    def test_with_validation_employee_cannot_edit_live_page(self):
        self.enable_validation()
        page = self.create_page(status=Page.Status.PUBLISHED)
        self.client.force_login(self.employee)
        url = reverse("gestionara-page-detail", kwargs={"page_id": page.pk})
        self.assertEqual(self.client.patch(url, {"title": "Changé"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

    def test_scheduling_requires_future_date(self):
        page = self.create_page()
        self.client.force_login(self.employee)
        past = (timezone.now() - timedelta(hours=1)).isoformat()
        self.assertEqual(self.set_status(page, "scheduled", published_at=past).status_code, 400)

        future = (timezone.now() + timedelta(hours=1)).isoformat()
        response = self.set_status(page, "scheduled", published_at=future)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_live"])

class MediaApiTests(CmsTestCase):
    def test_upload_requires_alt_and_real_image(self):
        self.client.force_login(self.employee)
        url = reverse("gestionara-media")

        response = self.client.post(url, {"file": image_file(), "alt": " "}, format="multipart")
        self.assertEqual(response.status_code, 400)

        fake = SimpleUploadedFile("page.svg", b"<svg onload='alert(1)'></svg>", content_type="image/svg+xml")
        response = self.client.post(url, {"file": fake, "alt": "Logo"}, format="multipart")
        self.assertEqual(response.status_code, 400)

        response = self.client.post(url, {"file": image_file(), "alt": "Façade du gîte"}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertEqual((response.data["width"], response.data["height"]), (40, 30))
        self.assertNotIn("photo", response.data["url"])

    @override_settings(GESTIONARA_MEDIA_MAX_SIZE=10)
    def test_upload_size_is_limited(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-media"), {"file": image_file(), "alt": "Photo"}, format="multipart")
        self.assertEqual(response.status_code, 400)

class SiteAdminApiTests(CmsTestCase):
    def test_only_staff_changes_settings_and_menus(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.patch(reverse("gestionara-settings"), {"validation_enabled": True}, format="json").status_code, 403)
        self.assertEqual(self.client.post(reverse("gestionara-menus"), {"location": "header", "label": "Gîtes", "url": "/gites/"}, format="json").status_code, 403)

        self.client.force_login(self.staff)
        self.assertEqual(self.client.patch(reverse("gestionara-settings"), {"validation_enabled": True}, format="json").status_code, 200)
        self.assertTrue(SiteSettings.load().validation_enabled)

    def test_menu_item_needs_page_or_safe_url(self):
        page = self.create_page()
        self.client.force_login(self.staff)
        url = reverse("gestionara-menus")
        self.assertEqual(self.client.post(url, {"location": "header", "label": "Vide"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"location": "header", "label": "Les deux", "page": page.pk, "url": "/x/"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"location": "header", "label": "Piège", "url": "javascript:alert(1)"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"location": "header", "label": "Gîtes", "page": page.pk}, format="json").status_code, 201)

class PublicPageTests(CmsTestCase):
    def test_only_live_pages_are_public(self):
        draft = self.create_page()
        self.assertEqual(self.client.get("/nos-gites/").status_code, 404)

        draft.status = Page.Status.SCHEDULED
        draft.published_at = timezone.now() + timedelta(hours=1)
        draft.save()
        self.assertEqual(self.client.get("/nos-gites/").status_code, 404)

        draft.published_at = timezone.now() - timedelta(minutes=1)
        draft.save()
        self.assertEqual(self.client.get("/nos-gites/").status_code, 200)

    def test_page_renders_blocks_escaped(self):
        media = Media.objects.create(file=image_file(), alt="Façade", original_name="photo.png", size=1)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            {"id": "a", "type": "paragraph", "text": "<script>alert(1)</script>"},
            {"id": "b", "type": "image", "media": media.pk, "caption": "Vue"},
            {"id": "c", "type": "contact_form"}
        ])
        html = self.client.get("/nos-gites/").content.decode()
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('alt="Façade"', html)
        self.assertIn('action="/contact/"', html)

    def test_preview_is_reserved_to_back_office(self):
        page = self.create_page()
        preview_url = reverse("gestionara-preview", kwargs={"page_id": page.pk})
        self.assertEqual(self.client.get(preview_url).status_code, 302)
        self.client.force_login(self.employee)
        response = self.client.get(preview_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "noindex")

    def test_menu_hides_unpublished_pages(self):
        page = self.create_page()
        MenuItem.objects.create(location="header", label="Nos gîtes", page=page)
        MenuItem.objects.create(location="footer", label="Réserver", url="/contact/")
        html = self.client.get("/").content.decode()
        self.assertNotIn("Nos gîtes", html)
        self.assertIn("Réserver", html)

    def test_admin_is_not_captured_by_cms(self):
        self.assertEqual(self.client.get("/admin/").status_code, 302)

from .models import PageView, VisitSalt, ContactSubmission, DailyStat
from .analytics import archive_old_stats

BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"

class PageViewCollectionTests(CmsTestCase):
    def visit(self, path, user_agent=BROWSER, ip="203.0.113.7", **headers):
        return self.client.get(path, HTTP_USER_AGENT=user_agent, HTTP_X_REAL_IP=ip, **headers)

    def test_view_is_recorded_without_ip(self):
        self.visit("/", HTTP_REFERER="https://www.google.fr/")
        view = PageView.objects.get()
        self.assertEqual(view.path, "/")
        self.assertEqual(view.source, "search")
        self.assertEqual(view.referrer_host, "google.fr")
        self.assertEqual(view.device, "desktop")
        self.assertNotIn("203.0.113.7", view.visitor)
        self.assertEqual(len(view.visitor), 64)

    def test_same_visitor_same_day_has_same_hash(self):
        self.visit("/")
        self.visit("/contact/", HTTP_REFERER="http://testserver/")
        self.visit("/", ip="198.51.100.4", user_agent=PHONE)
        hashes = list(PageView.objects.order_by("id").values_list("visitor", flat=True))
        self.assertEqual(hashes[0], hashes[1])
        self.assertNotEqual(hashes[0], hashes[2])
        self.assertEqual(PageView.objects.get(path="/contact/").source, "internal")
        self.assertEqual(PageView.objects.filter(device="mobile").count(), 1)

    def test_salt_changes_every_day_and_old_ones_are_deleted(self):
        VisitSalt.objects.create(day=timezone.localdate() - timedelta(days=1), value="ancien")
        self.visit("/")
        self.assertEqual(list(VisitSalt.objects.values_list("day", flat=True)), [timezone.localdate()])

    def test_bots_team_and_back_office_are_not_counted(self):
        self.visit("/", user_agent="Mozilla/5.0 (compatible; Googlebot/2.1)")
        self.visit("/", user_agent="")
        self.visit("/inconnue/")
        self.visit("/", HTTP_SEC_PURPOSE="prefetch")
        self.client.force_login(self.employee)
        self.visit("/")
        self.visit("/gestionara/")
        self.assertEqual(PageView.objects.count(), 0)

class StatsApiTests(CmsTestCase):
    def add_view(self, path="/", visitor="a", days_ago=0, source="direct", device="desktop", referrer_host=""):
        return PageView.objects.create(
            day=timezone.localdate() - timedelta(days=days_ago),
            path=path,
            visitor=visitor,
            source=source,
            device=device,
            referrer_host=referrer_host
        )

    def test_stats_need_back_office_access(self):
        visitor = User.objects.create_user("visiteur", "visiteur@example.com", "Mdp-solide-123")
        self.client.force_login(visitor)
        self.assertEqual(self.client.get(reverse("gestionara-stats")).status_code, 403)
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("gestionara-stats"), {"days": 12}).status_code, 400)

    def test_stats_count_visits_pages_sources_and_devices(self):
        self.create_page(title="Nos gîtes", slug="nos-gites")
        self.add_view("/", "a", source="search", referrer_host="google.fr")
        self.add_view("/nos-gites/", "a", source="internal")
        self.add_view("/nos-gites/", "b", device="mobile")
        self.add_view("/", "a", days_ago=1)
        self.add_view("/", "c", days_ago=10)
        ContactSubmission.objects.create(day=timezone.localdate())

        self.client.force_login(self.employee)
        data = self.client.get(reverse("gestionara-stats"), {"days": 7}).json()

        self.assertEqual(len(data["series"]), 7)
        self.assertEqual(data["series"][-1], {"day": timezone.localdate().isoformat(), "views": 3, "visits": 2, "contacts": 1})
        self.assertEqual(data["totals"], {"views": 4, "visits": 3, "contacts": 1})
        self.assertEqual(data["previous"], {"views": 1, "visits": 1, "contacts": 0})
        self.assertEqual(data["top_pages"][0], {"path": "/", "title": "Accueil", "views": 2})
        self.assertEqual(data["top_pages"][1]["title"], "Nos gîtes")
        sources = {row["key"]: row["visits"] for row in data["sources"]}
        self.assertEqual(sources, {"direct": 2, "search": 1, "social": 0, "website": 0})
        devices = {row["key"]: row["visits"] for row in data["devices"]}
        self.assertEqual(devices, {"desktop": 2, "mobile": 1, "tablet": 0})
        self.assertEqual(data["referrers"], [{"host": "google.fr", "visits": 1}])

    def test_old_raw_data_becomes_daily_totals(self):
        self.add_view("/", "a", days_ago=400)
        self.add_view("/", "a", days_ago=400)
        self.add_view("/", "b", days_ago=400)
        self.add_view("/", "c", days_ago=10)
        ContactSubmission.objects.create(day=timezone.localdate() - timedelta(days=400))

        archive_old_stats()

        self.assertEqual(PageView.objects.count(), 1)
        self.assertEqual(ContactSubmission.objects.count(), 0)
        stat = DailyStat.objects.get()
        self.assertEqual((stat.views, stat.visits, stat.contacts), (3, 2, 1))

    def test_contact_message_is_counted(self):
        with patch("voxeling_main.views.EmailMessage.send"):
            self.client.post(reverse("contact"), contact_data())
        self.assertEqual(ContactSubmission.objects.count(), 1)

def contact_data(**changes):
    return {
        "name": "Durand",
        "firstname": "Alice",
        "email": "alice@example.com",
        "message": "Bonjour, avez-vous de la place en juillet ?",
        "started": contact_token(time.time() - 30),
        **changes,
    }

class ContactFormValidationTests(TestCase):
    def test_required_fields(self):
        form = ClientContactForm(data={"started": contact_token(time.time() - 30)})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"name", "firstname", "email", "message"})

    def test_optional_fields_may_stay_empty(self):
        self.assertTrue(ClientContactForm(data=contact_data(telephone="", company="")).is_valid())

    def test_bad_email_and_long_phone_are_refused(self):
        form = ClientContactForm(data=contact_data(email="not-an-email", telephone="06123456789"))
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
        self.assertIn("telephone", form.errors)

    def test_public_pages_are_available(self):
        for view_name in ("index", "contact", "success", "legal", "privacy", "plan"):
            with self.subTest(view_name=view_name):
                self.assertEqual(self.client.get(reverse(view_name)).status_code, 200)

class ContactFormTests(TestCase):
    def setUp(self):
        cache.clear()

    def send(self, **changes):
        return self.client.post(reverse("contact"), contact_data(**changes))

    def test_message_is_sent(self):
        with patch("voxeling_main.views.EmailMessage.send") as send:
            response = self.send()
        self.assertRedirects(response, reverse("success"))
        send.assert_called_once()

    def test_honeypot_pretends_success_without_sending(self):
        with patch("voxeling_main.views.EmailMessage.send") as send:
            response = self.send(website="https://spam.example")
        self.assertRedirects(response, reverse("success"))
        send.assert_not_called()
        self.assertEqual(ContactSubmission.objects.count(), 0)

    def test_too_fast_or_missing_token_is_refused(self):
        with patch("voxeling_main.views.EmailMessage.send") as send:
            self.assertEqual(self.send(started=contact_token()).status_code, 200)
            self.assertEqual(self.send(started="").status_code, 200)
        send.assert_not_called()

    def test_subject_is_one_line(self):
        sent = []
        with patch("voxeling_main.views.EmailMessage.send", autospec=True, side_effect=lambda message, **kwargs: sent.append(message)):
            self.send(name="Durand\r\nBcc: x@example.com")
        self.assertEqual(sent[0].subject, "Nouveau message de contact = Durand Bcc: x@example.com Alice")
        self.assertEqual(sent[0].bcc, [])

    def test_sending_is_limited_per_hour(self):
        with patch("voxeling_main.views.EmailMessage.send") as send:
            for _ in range(5):
                self.send()
            response = self.send()
        self.assertEqual(send.call_count, 5)
        self.assertContains(response, "Réessayez dans une heure")

    def test_mail_server_failure_shows_a_message(self):
        with patch("voxeling_main.views.EmailMessage.send", side_effect=SMTPException("indisponible")):
            response = self.send()
        self.assertContains(response, "pas pu être envoyé")
        self.assertEqual(ContactSubmission.objects.count(), 0)

from .models import Document, SiteStyle
from .blocks import clean_blocks, parse_video, BlockError

def pdf_file(name="tarifs.pdf", content=b"%PDF-1.7\n%%EOF\n"):
    return SimpleUploadedFile(name, content, content_type="application/pdf")

class UserSettingsApiTests(CmsTestCase):
    def test_user_updates_own_profile_but_not_username(self):
        self.client.force_login(self.employee)
        response = self.client.patch(reverse("gestionara-current-user"), {
            "first_name": "Alice",
            "last_name": "Durand",
            "email": "alice@example.com",
            "username": "autre",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Alice")
        self.employee.refresh_from_db()
        self.assertEqual((self.employee.username, self.employee.email), ("employe", "alice@example.com"))

    def test_profile_email_must_stay_unique(self):
        self.client.force_login(self.employee)
        response = self.client.patch(reverse("gestionara-current-user"), {"email": "STAFF@example.com"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_password_change_checks_old_and_new_password(self):
        self.client.force_login(self.employee)
        url = reverse("gestionara-change-password")

        response = self.client.post(url, {"old_password": "faux", "new_password": "Nouveau-mdp-456"}, format="json")
        self.assertEqual(response.status_code, 400)
        response = self.client.post(url, {"old_password": "Mdp-solide-123", "new_password": "12345678"}, format="json")
        self.assertEqual(response.status_code, 400)

        response = self.client.post(url, {"old_password": "Mdp-solide-123", "new_password": "Nouveau-mdp-456"}, format="json")
        self.assertEqual(response.status_code, 204)
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.check_password("Nouveau-mdp-456"))
        # The current session stays open
        self.assertEqual(self.client.get(reverse("gestionara-current-user")).status_code, 200)

class SiteStyleTests(CmsTestCase):
    def test_only_staff_changes_style_and_values_are_checked(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("gestionara-style")).status_code, 200)
        self.assertEqual(self.client.patch(reverse("gestionara-style"), {"primary_color": "#ff0000"}, format="json").status_code, 403)

        self.client.force_login(self.staff)
        for data in (
            {"primary_color": "red;}</style><script>alert(1)</script>"},
            {"body_font": "Comic Sans"},
            {"corners": "weird"},
            {"site_name": "  "},
        ):
            self.assertEqual(self.client.patch(reverse("gestionara-style"), data, format="json").status_code, 400, data)

        response = self.client.patch(reverse("gestionara-style"), {
            "site_name": "Gîte des Pins",
            "primary_color": "#FFD000",
            "body_font": "lora",
            "corners": "square",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["primary_color"], "#ffd000")
        self.assertEqual(response.data["variables"]["--voxeling-on-ink"], "#000000")

    def test_site_uses_chosen_style(self):
        SiteStyle.objects.create(pk=1, site_name="Gîte des Pins", primary_color="#2e7d32", body_font="lora", corners="square")
        html = self.client.get("/").content.decode()
        self.assertIn("--voxeling-ink:#2e7d32;", html)
        self.assertIn("--site-font:'Lora', system-ui, serif;", html)
        self.assertIn("--site-radius:0px;", html)
        self.assertIn("family=Lora:wght@400..700", html)
        self.assertIn("Gîte des Pins", html)
        self.assertIn('data-bs-theme="dark"', html)

class DocumentApiTests(CmsTestCase):
    def test_only_real_pdf_is_accepted(self):
        self.client.force_login(self.employee)
        url = reverse("gestionara-documents")

        fake = SimpleUploadedFile("tarifs.pdf", b"<html><script>alert(1)</script>", content_type="application/pdf")
        self.assertEqual(self.client.post(url, {"file": fake, "title": "Tarifs"}, format="multipart").status_code, 400)
        self.assertEqual(self.client.post(url, {"file": pdf_file("tarifs.html"), "title": "Tarifs"}, format="multipart").status_code, 400)
        self.assertEqual(self.client.post(url, {"file": pdf_file(), "title": " "}, format="multipart").status_code, 400)

        response = self.client.post(url, {"file": pdf_file(), "title": "Tarifs 2027"}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["url"].endswith(".pdf"))
        self.assertNotIn("tarifs", response.data["url"])

    @override_settings(GESTIONARA_DOCUMENT_MAX_SIZE=10)
    def test_document_size_is_limited(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-documents"), {"file": pdf_file(), "title": "Tarifs"}, format="multipart")
        self.assertEqual(response.status_code, 400)

class NewBlocksTests(CmsTestCase):
    def test_video_links_are_recognised(self):
        self.assertEqual(parse_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10"), ("youtube", "dQw4w9WgXcQ"))
        self.assertEqual(parse_video("https://youtu.be/dQw4w9WgXcQ"), ("youtube", "dQw4w9WgXcQ"))
        self.assertEqual(parse_video("https://www.youtube.com/shorts/dQw4w9WgXcQ"), ("youtube", "dQw4w9WgXcQ"))
        self.assertEqual(parse_video("https://vimeo.com/76979871"), ("vimeo", "76979871"))
        self.assertIsNone(parse_video("javascript:alert(1)"))
        self.assertIsNone(parse_video("https://evil.example/watch?v=dQw4w9WgXcQ"))
        self.assertIsNone(parse_video("https://www.youtube.com/watch?v=x\"onload=1"))

    def test_columns_are_validated(self):
        paragraph = {"id": "p", "type": "paragraph", "text": "Bonjour"}
        cleaned = clean_blocks([{"id": "c", "type": "columns", "columns": [[paragraph], []]}])
        self.assertEqual(cleaned[0]["columns"], [[paragraph], []])

        for columns in ([[paragraph]], [[], [], [], []], [[{"id": "f", "type": "contact_form"}], []], [[{"id": "n", "type": "columns", "columns": [[], []]}], []]):
            with self.assertRaises(BlockError):
                clean_blocks([{"id": "c", "type": "columns", "columns": columns}])

    def test_file_block_needs_existing_document(self):
        with self.assertRaises(BlockError):
            clean_blocks([{"id": "f", "type": "file", "document": 999, "label": ""}])

    def test_page_renders_columns_video_and_file(self):
        document = Document.objects.create(file=pdf_file(), title="Tarifs 2027", size=2048)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            {"id": "c", "type": "columns", "columns": [
                [{"id": "p", "type": "paragraph", "text": "À gauche"}],
                [{"id": "f", "type": "file", "document": document.pk, "label": ""}],
            ]},
            {"id": "v", "type": "video", "url": "https://youtu.be/dQw4w9WgXcQ", "caption": "Visite"},
        ])
        html = self.client.get("/nos-gites/").content.decode()
        self.assertIn("--cms-columns: 2", html)
        self.assertIn("À gauche", html)
        self.assertIn("Tarifs 2027", html)
        self.assertIn(document.file.url, html)
        self.assertIn('data-embed-url="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1"', html)
        # No player loaded before the visitor clicks
        self.assertNotIn("<iframe", html)

class StaticVersionTests(CmsTestCase):
    def test_site_assets_carry_a_version(self):
        # A new style.css must never be hidden by the browser cache
        html = self.client.get("/").content.decode()
        self.assertRegex(html, r'voxeling_main/style\.css\?v=\d+"')
        self.assertRegex(html, r'voxeling_main/cms\.js\?v=\d+"')

from .models import UserPreferences

class HeaderFooterStyleTests(CmsTestCase):
    def test_header_and_footer_follow_the_style(self):
        self.client.force_login(self.staff)
        response = self.client.patch(reverse("gestionara-style"), {
            "header_color": "#FFFFFF",
            "header_shape": "straight",
            "header_sticky": True,
            "footer_color": "#123456",
            "footer_text": "  © Gîte des Pins  ",
            "instagram_url": "https://instagram.com/gitedespins",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["header_color"], "#ffffff")
        self.assertEqual(response.data["footer_text"], "© Gîte des Pins")

        self.client.logout()
        html = self.client.get(reverse("index")).content.decode()
        self.assertIn("header-straight sticky-top", html)
        self.assertIn('data-bs-theme="light"', html)
        self.assertIn("--site-footer:#123456", html)
        self.assertIn("© Gîte des Pins", html)
        self.assertIn('href="https://instagram.com/gitedespins"', html)

    def test_social_links_must_be_https(self):
        self.client.force_login(self.staff)
        for url in ("javascript:alert(1)", "http://facebook.com/gite"):
            response = self.client.patch(reverse("gestionara-style"), {"facebook_url": url}, format="json")
            self.assertEqual(response.status_code, 400, url)

class ImageWidthTests(CmsTestCase):
    def test_image_width_is_kept_between_bounds(self):
        media = Media.objects.create(file=image_file(), alt="Façade", original_name="photo.png", size=1)
        blocks = clean_blocks([
            {"id": "a", "type": "image", "media": media.pk, "caption": "", "width": 55},
            {"id": "b", "type": "image", "media": media.pk, "caption": ""},
        ])
        self.assertEqual(blocks[0]["width"], 55)
        self.assertNotIn("width", blocks[1])

        for width in (3, 120, "50%;}", True):
            with self.assertRaises(BlockError):
                clean_blocks([{"id": "c", "type": "image", "media": media.pk, "caption": "", "width": width}])

        self.create_page(status=Page.Status.PUBLISHED, content=blocks)
        html = self.client.get("/nos-gites/").content.decode()
        self.assertIn('style="--cms-image-width: 55%"', html)

class LanguageTests(CmsTestCase):
    def enable_english(self):
        site_settings = SiteSettings.load()
        site_settings.languages = ["fr", "en"]
        site_settings.save()

    def test_closed_language_has_no_addresses(self):
        self.create_page(status=Page.Status.PUBLISHED, slug="chambres", language="en")
        self.assertEqual(self.client.get("/en/").status_code, 404)
        self.assertEqual(self.client.get("/en/chambres/").status_code, 404)
        self.assertNotIn('hreflang="en"', self.client.get("/").content.decode())

    def test_english_site_uses_english_texts_pages_and_menus(self):
        self.enable_english()
        french = self.create_page(status=Page.Status.PUBLISHED, title="Chambres", slug="chambres")
        english = self.create_page(status=Page.Status.PUBLISHED, title="Rooms", slug="chambres", language="en", translation_of=french)
        MenuItem.objects.create(location=MenuItem.Location.HEADER, label="Nos chambres", page=french)
        MenuItem.objects.create(location=MenuItem.Location.HEADER, language="en", label="Our rooms", page=english)

        html = self.client.get("/en/chambres/").content.decode()
        self.assertIn('<html lang="en">', html)
        self.assertIn("<h1 class=\"apparition\">Rooms</h1>", html)
        self.assertIn("Our rooms", html)
        self.assertNotIn("Nos chambres", html)
        self.assertIn(">Home</a>", html)
        self.assertIn("Legal notice", html)
        # The language switch leads to the translation, also announced to search engines
        self.assertIn('href="/chambres/" hreflang="fr"', html)
        self.assertIn('hreflang="fr" href="http://testserver/chambres/"', html)

        html = self.client.get("/chambres/").content.decode()
        self.assertIn('<html lang="fr">', html)
        self.assertIn("Nos chambres", html)
        self.assertIn('href="/en/chambres/" hreflang="en"', html)

    def test_untranslated_page_points_to_the_other_home(self):
        self.enable_english()
        self.create_page(status=Page.Status.PUBLISHED, title="Chambres", slug="chambres")
        html = self.client.get("/chambres/").content.decode()
        self.assertIn('href="/en/" hreflang="en"', html)
        self.assertNotIn('rel="alternate" hreflang="en"', html)
        self.assertEqual(self.client.get("/en/chambres/").status_code, 404)

    def test_fixed_pages_exist_in_each_language(self):
        self.enable_english()
        html = self.client.get("/en/contact/").content.decode()
        self.assertIn("Contact us", html)
        self.assertIn('action="/en/contact/"', html)
        self.assertIn("First name *", html)
        self.assertIn('href="/contact/" hreflang="fr"', html)

    def test_slug_is_unique_per_language(self):
        self.client.force_login(self.employee)
        self.create_page(slug="chambres")
        url = reverse("gestionara-pages")
        self.assertEqual(self.client.post(url, {"title": "Rooms", "slug": "chambres", "language": "en"}, format="json").status_code, 201)
        response = self.client.post(url, {"title": "Chambres 2", "slug": "chambres"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("slug", response.data)
        self.assertEqual(self.client.post(url, {"title": "En", "slug": "en"}, format="json").status_code, 400)

    def test_translate_copies_the_page_as_a_linked_draft(self):
        self.client.force_login(self.employee)
        french = self.create_page(status=Page.Status.PUBLISHED, title="Chambres", slug="chambres", content=[{"id": "a", "type": "paragraph", "text": "Bonjour"}])
        url = reverse("gestionara-page-translate", kwargs={"page_id": french.pk})

        response = self.client.post(url, {"language": "en"}, format="json")
        self.assertEqual(response.status_code, 201)
        english = Page.objects.get(pk=response.data["id"])
        self.assertEqual((english.language, english.status, english.translation_of), ("en", Page.Status.DRAFT, french))
        self.assertEqual(english.content, french.content)

        self.assertEqual(self.client.post(url, {"language": "en"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"language": "de"}, format="json").status_code, 400)
        # An existing page's language doesn't change
        detail = reverse("gestionara-page-detail", kwargs={"page_id": english.pk})
        self.assertEqual(self.client.patch(detail, {"language": "fr"}, format="json").status_code, 400)

    def test_deleting_the_original_keeps_translations_together(self):
        french = self.create_page(slug="chambres")
        english = self.create_page(slug="chambres", language="en", translation_of=french)
        other = self.create_page(slug="chambres-2", language="en", translation_of=french)
        french.delete()
        english.refresh_from_db()
        other.refresh_from_db()
        self.assertIsNone(english.translation_of)
        self.assertEqual(other.translation_of, english)

    def test_only_known_languages_are_enabled_and_default_stays(self):
        self.client.force_login(self.staff)
        url = reverse("gestionara-settings")
        self.assertEqual(self.client.patch(url, {"languages": ["xx"]}, format="json").status_code, 400)
        response = self.client.patch(url, {"languages": ["en"]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["languages"], ["fr", "en"])
        self.assertEqual(self.client.patch(url, {"languages": []}, format="json").data["languages"], ["fr"])

        self.client.force_login(self.employee)
        self.assertEqual(self.client.patch(url, {"languages": ["en"]}, format="json").status_code, 403)

class InterfaceLanguageTests(CmsTestCase):
    def test_user_chooses_gestionara_language(self):
        self.client.force_login(self.employee)
        url = reverse("gestionara-current-user")
        self.assertEqual(self.client.get(url).data["language"], "fr")

        response = self.client.patch(url, {"language": "en"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["language"], "en")
        self.assertEqual(UserPreferences.objects.get(user=self.employee).language, "en")

        self.assertEqual(self.client.patch(url, {"language": "klingon"}, format="json").status_code, 400)

import json as json_module
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from .modules.checks import check_modules
from .modules.manifest import ManifestError, validate_manifest
from .version import GESTIONARA_VERSION

def manifest(**fields):
    data = {
        "name": "chambres",
        "label": "Chambres",
        "version": "1.0.0",
        "author": "Voxeling",
        "description": "Présentation des chambres",
        "gestionara": "0.7.0",
    }
    data.update(fields)
    return data

class ModuleManifestTests(SimpleTestCase):
    def test_valid_manifest_gets_defaults(self):
        cleaned = validate_manifest(manifest(permissions=[{"codename": "gerer", "label": "Gérer"}]), "chambres")
        self.assertEqual(cleaned["dependencies"], [])
        self.assertEqual(cleaned["permissions"][0]["default_groups"], [])

    def test_invalid_manifests_are_refused(self):
        for data, folder in (
            (manifest(), "autre_dossier"),
            (manifest(name="Chambres"), "Chambres"),
            (manifest(version="1.0"), "chambres"),
            (manifest(label=""), "chambres"),
            (manifest(dependencies="paiement"), "chambres"),
            (manifest(permissions=[{"codename": "gerer"}]), "chambres"),
            (manifest(permissions=[{"codename": "gerer", "label": "Gérer", "default_groups": ["Admin"]}]), "chambres"),
            (manifest(permissions=[{"codename": "gerer", "label": "A"}, {"codename": "gerer", "label": "B"}]), "chambres"),
        ):
            with self.assertRaises(ManifestError, msg=data):
                validate_manifest(data, folder)

    def test_version_matches_package_json(self):
        package = json_module.loads((Path(settings.BASE_DIR) / "gestionara" / "package.json").read_text())
        self.assertEqual(package["version"], GESTIONARA_VERSION)

    def test_unknown_module_in_settings_is_reported(self):
        with override_settings(GESTIONARA_MODULES=[*settings.GESTIONARA_MODULES, "inconnu"]):
            errors = check_modules()
        self.assertIn("gestionara.E001", [error.id for error in errors])

class ModuleApiWithoutModulesTests(CmsTestCase):
    def test_list_is_for_gestionara_users_and_toggle_for_staff(self):
        url = reverse("gestionara-modules")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.patch(reverse("gestionara-module-detail", kwargs={"name": "inconnu"}), {"enabled": True}, format="json").status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.patch(reverse("gestionara-module-detail", kwargs={"name": "inconnu"}), {"enabled": True}, format="json").status_code, 404)

    def test_block_of_absent_module_is_kept_but_never_shown(self):
        blocks = clean_blocks([{"id": "a", "type": "absent.carte", "data": {"zoom": 3}}])
        self.assertEqual(blocks, [{"id": "a", "type": "absent.carte", "data": {"zoom": 3}}])
        self.create_page(status=Page.Status.PUBLISHED, content=blocks)
        self.assertEqual(self.client.get("/nos-gites/").status_code, 200)

        with self.assertRaises(BlockError):
            clean_blocks([{"id": "b", "type": "absent.carte", "data": {"x": "a" * 30000}}])
