"""
-> Gestionara - tests_modules.py
-> Tests: Python SDK and prebuilt module front ends
-> Copyright (c) Voxeling. All rights reserved.
"""

import re
import tempfile
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.test import SimpleTestCase

from .models import SiteStyle
from .modules.config import ModuleConfig
from .views import module_front

class ModuleFrontTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def config(self):
        config = SimpleNamespace(path=str(self.root), module_name="demo", manifest={"version": "1.2.0"})
        config.front_assets = ModuleConfig.front_assets.fget(config)
        return config

    def add(self, *files):
        for file in files:
            path = self.root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("")

    def test_prebuilt_front_is_served_with_its_version(self):
        self.add("static/demo/front/index.js", "static/demo/front/index.css")
        self.assertEqual(module_front(self.config()), {
            "js": "/static/demo/front/index.js?v=1.2.0",
            "css": "/static/demo/front/index.css?v=1.2.0",
        })

    def test_stylesheet_is_optional(self):
        self.add("static/demo/front/index.js")
        self.assertIsNone(module_front(self.config())["css"])

    def test_sources_win_over_a_leftover_build(self):
        self.add("static/demo/front/index.js", "front/index.tsx")
        self.assertIsNone(module_front(self.config()))

    def test_module_without_screen(self):
        self.assertIsNone(module_front(self.config()))

class SdkTests(SimpleTestCase):
    def test_example_module_only_uses_the_sdk(self):
        # Its tests are part of Gestionara and may look inside
        for path in (settings.BASE_DIR / "modules" / "exemple").rglob("*.py"):
            if path.name != "tests.py":
                with self.subTest(path=path.name):
                    self.assertNotIn("voxeling_main", path.read_text(encoding="utf-8"))

    def test_sdk_exports(self):
        from gestionara_sdk import invoicing, security
        self.assertTrue(security.is_safe_url("/contact/"))
        self.assertFalse(security.is_safe_url("javascript:alert(1)"))
        self.assertTrue(callable(invoicing.create_draft_invoice))

    def test_former_css_names_still_work(self):
        # Modules and page styles written before the SDK use --voxeling-*
        css = (settings.BASE_DIR / "voxeling_main/static/voxeling_main/style.css").read_text(encoding="utf-8")
        aliases = dict(re.findall(r"(--voxeling-[a-z-]+): var\((--site-[a-z-]+)\);", css))
        self.assertEqual(set(aliases), {"--voxeling-ink", "--voxeling-on-ink", "--voxeling-accent", "--voxeling-background"})
        self.assertLessEqual(set(aliases.values()), set(SiteStyle().css_variables()))
