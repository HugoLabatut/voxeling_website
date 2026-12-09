"""
-> Gestionara - tests.py
-> Example module: tests
-> Copyright (c) Voxeling. All rights reserved.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from voxeling_main.blocks import BlockError, blocks_for_display, clean_blocks
from voxeling_main.models import InstalledModule, ModuleTaskRun, Page
from voxeling_main.modules.registry import get_module
from voxeling_main.modules.sync import sync_modules, uninstall_module
from voxeling_main.modules.tasks import run_due_tasks
from .models import Annonce

# Run only when the module is installed:
#   GESTIONARA_MODULES=exemple python manage.py test voxeling_main modules

User = get_user_model()


class ExempleTestCase(TestCase):
    def setUp(self):
        sync_modules()
        self.client = APIClient()
        self.staff = User.objects.create_user("staff", "staff@example.com", "Mdp-solide-123", is_staff=True)
        employee_group = Group.objects.get_or_create(name="Employee")[0]
        self.employee = User.objects.create_user("employe", "employe@example.com", "Mdp-solide-123")
        self.employee.groups.add(employee_group)
        self.reviewer = User.objects.create_user("relecteur", "relecteur@example.com", "Mdp-solide-123")
        self.reviewer.groups.add(employee_group, Group.objects.get_or_create(name="Reviewer")[0])

    def enable(self):
        InstalledModule.objects.filter(name="exemple").update(enabled=True)


class InstallationTests(ExempleTestCase):
    def test_module_is_installed_disabled_with_its_permission(self):
        installed = InstalledModule.objects.get(name="exemple")
        self.assertEqual((installed.version, installed.enabled), ("1.0.0", False))
        # Granted by default to the Employee role (manifest.json)
        self.assertTrue(self.employee.has_perm("exemple.gerer_annonces"))

    def test_disabled_module_has_no_addresses(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/api/gestionara/modules/exemple/annonces/").status_code, 404)
        self.assertEqual(self.client.get("/exemple/").status_code, 404)
        self.enable()
        self.assertEqual(self.client.get("/api/gestionara/modules/exemple/annonces/").status_code, 200)
        self.assertEqual(self.client.get("/exemple/").status_code, 200)

    def test_staff_enables_module_and_chooses_roles(self):
        url = reverse("gestionara-module-detail", kwargs={"name": "exemple"})
        self.client.force_login(self.employee)
        self.assertEqual(self.client.patch(url, {"enabled": True}, format="json").status_code, 403)
        modules = self.client.get(reverse("gestionara-modules")).data
        self.assertEqual(modules, [])

        self.client.force_login(self.staff)
        response = self.client.patch(url, {"enabled": True, "permissions": {"gerer_annonces": ["Reviewer"]}}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["enabled"])
        self.assertEqual(response.data["permissions"][0]["groups"], ["Reviewer"])
        self.assertEqual(self.client.patch(url, {"permissions": {"gerer_annonces": ["Admin"]}}, format="json").status_code, 400)

        employee = User.objects.get(pk=self.employee.pk)
        self.assertFalse(employee.has_perm("exemple.gerer_annonces"))
        self.client.force_login(employee)
        modules = self.client.get(reverse("gestionara-modules")).data
        self.assertEqual(modules[0]["granted"], [])
        self.assertNotIn("permissions", modules[0])


class ApiTests(ExempleTestCase):
    def test_permission_protects_the_api(self):
        self.enable()
        url = "/api/gestionara/modules/exemple/annonces/"
        Group.objects.get(name="Employee").permissions.clear()

        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get("/api/gestionara/modules/exemple/resume/").status_code, 200)

        self.client.force_login(self.staff)
        response = self.client.post(url, {"texte": "Fermé le 25 décembre", "lien": "javascript:alert(1)"}, format="json")
        self.assertEqual(response.status_code, 400)
        response = self.client.post(url, {"texte": "Fermé le 25 décembre"}, format="json")
        self.assertEqual(response.status_code, 201)


class BlockTests(ExempleTestCase):
    def test_block_is_checked_by_the_module_and_shown_on_the_site(self):
        self.enable()
        Annonce.objects.create(texte="<b>Piscine ouverte</b>")
        with self.assertRaises(BlockError):
            clean_blocks([{"id": "a", "type": "exemple.annonces", "data": {"style": "rouge"}}])
        blocks = clean_blocks([{"id": "a", "type": "exemple.annonces", "data": {"style": "alerte", "inconnu": 1}}])
        self.assertEqual(blocks[0]["data"], {"style": "alerte", "nombre": 3})

        Page.objects.create(title="Infos", slug="infos", status=Page.Status.PUBLISHED, content=blocks)
        html = self.client.get("/infos/").content.decode()
        self.assertIn("exemple-annonces-alerte", html)
        self.assertIn("&lt;b&gt;Piscine ouverte&lt;/b&gt;", html)
        self.assertIn("exemple/site.css", html)

    def test_block_disappears_when_module_is_disabled_or_nothing_to_show(self):
        blocks = [{"id": "a", "type": "exemple.annonces", "data": {"style": "info", "nombre": 3}}]
        Annonce.objects.create(texte="Piscine ouverte")
        self.assertEqual(blocks_for_display(blocks), [])
        self.enable()
        self.assertEqual(len(blocks_for_display(blocks)), 1)
        Annonce.objects.update(active=False)
        self.assertEqual(blocks_for_display(blocks), [])

    def test_module_name_is_a_reserved_page_address(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-pages"), {"title": "Exemple", "slug": "exemple"}, format="json")
        self.assertEqual(response.status_code, 400)


class TaskTests(ExempleTestCase):
    def test_tasks_run_when_due_and_only_for_enabled_modules(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        annonce = Annonce.objects.create(texte="Soldes", fin=yesterday)
        self.assertEqual(run_due_tasks(), [])

        self.enable()
        self.assertEqual(run_due_tasks(), [("exemple", "desactiver_annonces_passees", True)])
        annonce.refresh_from_db()
        self.assertFalse(annonce.active)
        # Not due before an hour
        self.assertEqual(run_due_tasks(), [])
        self.assertEqual(len(run_due_tasks(timezone.now() + timedelta(hours=2))), 1)
        self.assertEqual(ModuleTaskRun.objects.get().last_error, "")


class UninstallTests(TransactionTestCase):
    def tearDown(self):
        # Restore the module tables for the other tests
        call_command("migrate", "exemple", verbosity=0)
        sync_modules()

    def test_uninstall_exports_data_then_removes_tables_and_state(self):
        sync_modules()
        Annonce.objects.create(texte="Piscine ouverte")
        export = self._export_path()

        uninstall_module(get_module("exemple"), export)

        self.assertIn("Piscine ouverte", open(export, encoding="utf-8").read())
        self.assertNotIn(Annonce._meta.db_table, connection.introspection.table_names())
        self.assertFalse(InstalledModule.objects.filter(name="exemple").exists())

    def _export_path(self):
        import tempfile
        handle = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
        handle.close()
        self.addCleanup(lambda: __import__("os").remove(handle.name))
        return handle.name
