"""Texte enrichi des blocs « Texte » : le HTML de l'éditeur, réduit à une liste fermée de balises.

Tout le reste (attributs, styles, scripts, images, iframes...) est retiré : le HTML gardé
s'affiche tel quel sur le site, il ne doit rien pouvoir y exécuter.
"""
from html import escape
from html.parser import HTMLParser

# Balise de l'éditeur → balise gardée (les navigateurs produisent les deux formes)
ALLOWED_TAGS = {
    "p": "p",
    "div": "p",
    "br": "br",
    "strong": "strong",
    "b": "strong",
    "em": "em",
    "i": "em",
    "u": "u",
    "s": "s",
    "strike": "s",
    "del": "s",
    "a": "a",
    "ul": "ul",
    "ol": "ol",
    "li": "li",
}

VOID_TAGS = {"br"}

# Balises dont le contenu même est retiré, pas seulement la balise
DROPPED_CONTENT_TAGS = {"script", "style", "template", "iframe", "object", "embed", "svg", "math", "noscript", "textarea", "select", "head", "title"}

class RichTextCleaner(HTMLParser):
    def __init__(self, is_safe_url):
        super().__init__(convert_charrefs=True)
        self.is_safe_url = is_safe_url
        self.output = []
        self.open_tags = []
        self.dropping = 0
        self.text_length = 0

    def handle_starttag(self, tag, attrs):
        if tag in DROPPED_CONTENT_TAGS:
            self.dropping += 1
            return
        if self.dropping or tag not in ALLOWED_TAGS:
            return
        kept = ALLOWED_TAGS[tag]

        if kept == "p" and "p" in self.open_tags:
            # Un paragraphe ne s'imbrique pas dans un autre : le précédent se ferme
            self.close_until("p")
        if kept == "li" and not any(parent in ("ul", "ol") for parent in self.open_tags):
            return

        if kept == "a":
            href = (dict(attrs).get("href") or "").strip()
            if not href or not self.is_safe_url(href):
                # Lien refusé : le texte reste, sans le lien
                return
            external = href.startswith(("http://", "https://"))
            target = ' target="_blank" rel="noopener"' if external else ""
            self.output.append(f'<a href="{escape(href)}"{target}>')
        else:
            self.output.append(f"<{kept}>")

        if kept not in VOID_TAGS:
            self.open_tags.append(kept)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in DROPPED_CONTENT_TAGS:
            self.dropping -= 1

    def handle_endtag(self, tag):
        if tag in DROPPED_CONTENT_TAGS:
            self.dropping = max(0, self.dropping - 1)
            return
        if self.dropping or tag not in ALLOWED_TAGS:
            return
        kept = ALLOWED_TAGS[tag]
        if kept in self.open_tags:
            self.close_until(kept)

    def close_until(self, tag):
        while self.open_tags:
            closed = self.open_tags.pop()
            self.output.append(f"</{closed}>")
            if closed == tag:
                return

    def handle_data(self, data):
        if self.dropping:
            return
        self.text_length += len(data.strip())
        self.output.append(escape(data, quote=False))

    def result(self):
        self.close()
        self.close_until(None)
        return "".join(self.output).strip()

def clean_rich_text(html, is_safe_url):
    # Renvoie (HTML nettoyé, longueur du texte visible)
    cleaner = RichTextCleaner(is_safe_url)
    cleaner.feed(html)
    cleaned = cleaner.result()
    return cleaned, cleaner.text_length
