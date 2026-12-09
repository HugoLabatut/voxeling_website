"""
-> Gestionara - tests_editor.py
-> Tests: page editor blocks and custom code
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.urls import reverse
from django.utils import translation

from .blocks import clean_blocks, is_safe_url
from .models import Media, Page
from .modules.contract import BlockError
from .rich_text import clean_rich_text
from .tests import CmsTestCase, image_file

def clean(html):
    return clean_rich_text(html, is_safe_url)[0]

class RichTextCleanerTests(CmsTestCase):
    def test_keeps_allowed_formatting(self):
        html = '<p><strong>Gras</strong>, <em>italique</em>, <u>souligné</u>, <s>barré</s><br>suite</p><ul><li>un</li></ul><ol><li>deux</li></ol>'
        self.assertEqual(clean(html), html)

    def test_browser_tags_become_kept_tags(self):
        self.assertEqual(clean("<div><b>a</b> <i>b</i> <strike>c</strike></div>"), "<p><strong>a</strong> <em>b</em> <s>c</s></p>")

    def test_removes_scripts_attributes_and_unknown_tags(self):
        html = (
            '<p style="color:red" onclick="alert(1)">Texte<script>alert(1)</script>'
            '<img src=x onerror=alert(1)><span class="x">suite</span><iframe src="https://exemple.fr">x</iframe></p>'
            '<style>body{display:none}</style>'
        )
        self.assertEqual(clean(html), "<p>Textesuite</p>")

    def test_unsafe_links_lose_their_link_not_their_text(self):
        self.assertEqual(clean('<a href="javascript:alert(1)">ici</a>'), "ici")
        self.assertEqual(clean('<a href="jav&#x61;script:alert(1)">ici</a>'), "ici")
        self.assertEqual(clean('<a href=" java\tscript:alert(1)">ici</a>'), "ici")
        self.assertEqual(clean('<a href="//pirate.example">ici</a>'), "ici")

    def test_links_are_kept_and_external_ones_open_apart(self):
        self.assertEqual(clean('<a href="/contact/" title="x">contact</a>'), '<a href="/contact/">contact</a>')
        self.assertEqual(
            clean('<a href="https://exemple.fr/?a=1&b=&quot;2">site</a>'),
            '<a href="https://exemple.fr/?a=1&amp;b=&quot;2" target="_blank" rel="noopener">site</a>'
        )

    def test_text_is_escaped_and_tags_are_closed(self):
        self.assertEqual(clean("<p>1 &lt; 2 <strong>gras"), "<p>1 &lt; 2 <strong>gras</strong></p>")
        self.assertEqual(clean("<li>hors liste</li>"), "hors liste")

class BlockOptionsTests(CmsTestCase):
    def setUp(self):
        super().setUp()
        self.media = Media.objects.create(file=image_file(), alt="Façade", original_name="photo.png", size=1)
        self.other = Media.objects.create(file=image_file("autre.png"), alt="Jardin", original_name="autre.png", size=1)

    def test_html_paragraph_is_cleaned(self):
        cleaned = clean_blocks([{"id": "a", "type": "paragraph", "format": "html", "text": "<p onclick='x'><b>Bonjour</b></p><script>x</script>"}])
        self.assertEqual(cleaned[0], {"id": "a", "type": "paragraph", "format": "html", "text": "<p><strong>Bonjour</strong></p>"})

    def test_html_paragraph_needs_visible_text(self):
        with self.assertRaisesMessage(BlockError, "obligatoire"):
            clean_blocks([{"id": "a", "type": "paragraph", "format": "html", "text": "<p><br></p>"}])

    def test_plain_paragraph_still_accepted(self):
        cleaned = clean_blocks([{"id": "a", "type": "paragraph", "text": "1 < 2"}])
        self.assertEqual(cleaned[0], {"id": "a", "type": "paragraph", "text": "1 < 2"})

    def test_image_alignment(self):
        cleaned = clean_blocks([{"id": "a", "type": "image", "media": self.media.pk, "caption": "", "width": 50, "align": "center"}])
        self.assertEqual(cleaned[0]["align"], "center")
        # Left, the default, isn't stored
        cleaned = clean_blocks([{"id": "a", "type": "image", "media": self.media.pk, "caption": "", "align": "left"}])
        self.assertNotIn("align", cleaned[0])
        with self.assertRaisesMessage(BlockError, "s'ancre"):
            clean_blocks([{"id": "a", "type": "image", "media": self.media.pk, "caption": "", "align": "haut"}])

    def test_gallery_captions_follow_its_images(self):
        cleaned = clean_blocks([{
            "id": "a",
            "type": "gallery",
            "media": [self.media.pk, self.other.pk],
            "captions": {str(self.media.pk): "  La façade  ", str(self.other.pk): "", "999": "image retirée"},
        }])
        self.assertEqual(cleaned[0]["captions"], {str(self.media.pk): "La façade"})

    def test_gallery_without_captions_keeps_its_shape(self):
        cleaned = clean_blocks([{"id": "a", "type": "gallery", "media": [self.media.pk]}])
        self.assertEqual(cleaned[0], {"id": "a", "type": "gallery", "media": [self.media.pk]})

    def test_gallery_caption_must_be_short_text(self):
        with self.assertRaises(BlockError):
            clean_blocks([{"id": "a", "type": "gallery", "media": [self.media.pk], "captions": {str(self.media.pk): 3}}])
        with self.assertRaises(BlockError):
            clean_blocks([{"id": "a", "type": "gallery", "media": [self.media.pk], "captions": {str(self.media.pk): "x" * 256}}])

    def test_gallery_carousel_options(self):
        media = [self.media.pk, self.other.pk]
        cleaned = clean_blocks([{"id": "a", "type": "gallery", "media": media, "layout": "carousel", "autoplay": True, "interval": 8}])
        self.assertEqual(cleaned[0], {"id": "a", "type": "gallery", "media": media, "layout": "carousel", "autoplay": True, "interval": 8})
        # In grid mode, carousel settings aren't kept
        cleaned = clean_blocks([{"id": "a", "type": "gallery", "media": media, "layout": "grid", "autoplay": True}])
        self.assertEqual(cleaned[0], {"id": "a", "type": "gallery", "media": media})
        for bad in ({"layout": "mosaique"}, {"layout": "carousel", "interval": 1}, {"layout": "carousel", "interval": 16}, {"layout": "carousel", "autoplay": "oui"}):
            with self.assertRaises(BlockError, msg=bad):
                clean_blocks([{"id": "a", "type": "gallery", "media": media, **bad}])

    def test_public_carousel(self):
        translation.activate("fr")
        self.addCleanup(translation.deactivate)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            {"id": "1b2-c\"><x", "type": "gallery", "media": [self.media.pk, self.other.pk], "captions": {str(self.other.pk): "Le jardin"}, "layout": "carousel", "autoplay": True, "interval": 4},
            {"id": "b", "type": "gallery", "media": [self.media.pk], "layout": "carousel", "autoplay": False, "interval": 5},
        ])
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertContains(response, 'id="cms-carousel-1b2-cx"')
        self.assertContains(response, 'data-bs-target="#cms-carousel-1b2-cx"', count=4)
        self.assertContains(response, 'data-bs-ride="carousel" data-bs-interval="4000"')
        self.assertContains(response, "<figcaption>Le jardin</figcaption>", html=True)
        # A single image: no arrows, no indicators, no autoplay
        self.assertContains(response, 'id="cms-carousel-b" class="carousel slide cms-carousel" data-bs-interval="false"')
        self.assertContains(response, 'data-bs-slide="prev"', count=1)

    def test_public_page_shows_options(self):
        translation.activate("fr")
        self.addCleanup(translation.deactivate)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            {"id": "a", "type": "paragraph", "format": "html", "text": "<p><strong>Bienvenue</strong> au gîte</p>"},
            {"id": "b", "type": "paragraph", "text": "Ancien <texte>"},
            {"id": "c", "type": "image", "media": self.media.pk, "caption": "", "width": 50, "align": "right"},
            {"id": "d", "type": "gallery", "media": [self.media.pk, self.other.pk], "captions": {str(self.other.pk): "Le jardin"}},
        ])
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertContains(response, '<div class="cms-text"><p><strong>Bienvenue</strong> au gîte</p></div>', html=True)
        self.assertContains(response, "<p>Ancien &lt;texte&gt;</p>", html=True)
        self.assertContains(response, "cms-figure-right")
        self.assertContains(response, "<figcaption>Le jardin</figcaption>", html=True)
        self.assertContains(response, 'alt="Façade"', count=2)

    def test_html_stored_without_api_is_cleaned_at_display(self):
        translation.activate("fr")
        self.addCleanup(translation.deactivate)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            {"id": "a", "type": "paragraph", "format": "html", "text": "<p>Texte<script>alert(1)</script></p>"},
        ])
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertNotContains(response, "alert(1)")

class CustomCodeTests(CmsTestCase):
    def setUp(self):
        super().setUp()
        translation.activate("fr")
        self.addCleanup(translation.deactivate)
        self.page = self.create_page(status=Page.Status.DRAFT)
        self.url = reverse("gestionara-page-detail", kwargs={"page_id": self.page.pk})

    def test_staff_sets_custom_code(self):
        self.client.force_login(self.staff)
        response = self.client.patch(self.url, {"custom_css": " h1 { color: red; } ", "custom_js": "console.log('ok');"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.page.refresh_from_db()
        self.assertEqual(self.page.custom_css, "h1 { color: red; }")
        self.assertEqual(self.page.custom_js, "console.log('ok');")

    def test_editor_cannot_change_custom_code(self):
        self.client.force_login(self.employee)
        response = self.client.patch(self.url, {"custom_js": "fetch('/api/')"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("administrateur", str(response.data["custom_js"]))
        response = self.client.post(reverse("gestionara-pages"), {"title": "Autre", "slug": "autre", "custom_css": "h1{}"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_editor_still_saves_page_with_existing_code(self):
        Page.objects.filter(pk=self.page.pk).update(custom_js="console.log('ok');")
        self.client.force_login(self.employee)
        response = self.client.patch(self.url, {"title": "Nouveau titre", "custom_js": "console.log('ok');"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)

    def test_code_cannot_close_its_tag(self):
        self.client.force_login(self.staff)
        for field, code in (("custom_js", "x</SCRIPT><script>alert(1)"), ("custom_css", "</style><script>"), ("custom_js", "<!-- x")):
            response = self.client.patch(self.url, {field: code}, format="json")
            self.assertEqual(response.status_code, 400, code)

    def test_code_is_added_to_public_page_and_translation(self):
        Page.objects.filter(pk=self.page.pk).update(status=Page.Status.PUBLISHED, custom_css="h1 { color: red; }", custom_js="window.essai = 1;")
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertContains(response, "<style>h1 { color: red; }</style>")
        self.assertContains(response, "<script>window.essai = 1;</script>")

        self.client.force_login(self.employee)
        response = self.client.post(reverse("gestionara-page-translate", kwargs={"page_id": self.page.pk}), {"language": "en"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["custom_js"], "window.essai = 1;")

    def test_pages_without_code_add_nothing(self):
        Page.objects.filter(pk=self.page.pk).update(status=Page.Status.PUBLISHED)
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertNotContains(response, "<style></style>")
        self.assertNotContains(response, "<script></script>")

class SectionBlockTests(CmsTestCase):
    def setUp(self):
        super().setUp()
        self.media = Media.objects.create(file=image_file(), alt="Façade", original_name="photo.png", size=1)

    def section(self, **fields):
        return {"id": "s", "type": "section", "blocks": [{"id": "t", "type": "heading", "level": 2, "text": "Nos gîtes"}], **fields}

    def test_defaults_are_not_stored(self):
        cleaned = clean_blocks([self.section(width="boxed", text="auto", padding="medium")])
        self.assertEqual(cleaned[0], {"id": "s", "type": "section", "blocks": [{"id": "t", "type": "heading", "level": 2, "text": "Nos gîtes"}]})

    def test_options_are_checked(self):
        cleaned = clean_blocks([self.section(width="bleed", background="#1371FF", background_media=self.media.pk, overlay=40, text="light", padding="large")])
        self.assertEqual(cleaned[0]["width"], "bleed")
        self.assertEqual(cleaned[0]["background"], "#1371ff")
        self.assertEqual(cleaned[0]["overlay"], 40)
        for bad in ({"width": "max"}, {"background": "red"}, {"background": "#123"}, {"background_media": self.media.pk, "overlay": 90}, {"text": "bleu"}, {"padding": "xl"}):
            with self.assertRaises(BlockError, msg=bad):
                clean_blocks([self.section(**bad)])

    def test_section_contents(self):
        # Columns and form inside a section: yes; nested section: no
        inner = [{"id": "c", "type": "columns", "columns": [[{"id": "p", "type": "paragraph", "text": "a"}], []]}, {"id": "f", "type": "contact_form"}]
        self.assertEqual(len(clean_blocks([{"id": "s", "type": "section", "blocks": inner}])[0]["blocks"]), 2)
        with self.assertRaisesMessage(BlockError, "dans une section"):
            clean_blocks([{"id": "s", "type": "section", "blocks": [{"id": "s2", "type": "section", "blocks": []}]}])
        with self.assertRaisesMessage(BlockError, "dans une colonne"):
            clean_blocks([{"id": "s", "type": "section", "blocks": [{"id": "c", "type": "columns", "columns": [[{"id": "f", "type": "contact_form"}], []]}]}])

    def test_background_image_must_exist(self):
        with self.assertRaisesMessage(BlockError, "n'existent plus"):
            clean_blocks([self.section(background_media=999)])

    def test_public_rendering(self):
        translation.activate("fr")
        self.addCleanup(translation.deactivate)
        self.create_page(status=Page.Status.PUBLISHED, content=[
            self.section(width="full", background="#ffffff", padding="large"),
            self.section(width="bleed", background_media=self.media.pk, overlay=50),
        ])
        response = self.client.get(reverse("cms-page", kwargs={"slug": "nos-gites"}))
        self.assertContains(response, "cms-section cms-section-full cms-section-padding-large cms-section-filled")
        # Dark text on white, light text on a veiled image
        self.assertContains(response, "--cms-section-background: #ffffff;--cms-section-text: #000000;")
        self.assertContains(response, "--cms-section-text: #ffffff;--cms-section-image: url(")
        self.assertContains(response, "--cms-section-overlay: 0.50;")
        self.assertContains(response, 'class="cms-section-inner container"')
        self.assertContains(response, "<h2>Nos gîtes</h2>", count=2, html=True)
