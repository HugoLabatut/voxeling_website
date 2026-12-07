import base64
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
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

    # Modification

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

    # Création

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

    # Authentification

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
        self.assertIsNone(cache.get("gestionara-login-attempts:staff"))

# CMS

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
