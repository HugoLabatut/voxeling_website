"""
-> Gestionara - blocks.py
-> Page blocks: validation on save and preparation for display
-> Copyright (c) Voxeling. All rights reserved.
"""

import json
import re
from urllib.parse import parse_qs, urlparse

from .models import Media, Document, readable_text_on
from .modules.contract import BlockError
from .modules.registry import enabled_module_names, module_blocks
from .rich_text import clean_rich_text

BLOCK_TYPES = ("heading", "paragraph", "image", "gallery", "button", "contact_form", "columns", "video", "file", "section")

# No nested columns and no form in a column
COLUMN_BLOCK_TYPES = ("heading", "paragraph", "image", "gallery", "button", "video", "file")
COLUMN_COUNTS = (2, 3)
COLUMN_MAX_BLOCKS = 20

# No nested sections
SECTION_BLOCK_TYPES = tuple(block_type for block_type in BLOCK_TYPES if block_type != "section")
SECTION_MAX_BLOCKS = 30
# boxed: page width; full: full-width background, centered content; bleed: background and content edge to edge
SECTION_WIDTHS = ("boxed", "full", "bleed")
SECTION_PADDINGS = ("none", "small", "medium", "large")
SECTION_TEXTS = ("auto", "light", "dark")
SECTION_MAX_OVERLAY = 80
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
VIMEO_ID = re.compile(r"^[0-9]{1,12}$")

ALLOWED_URL_SCHEMES = ("http", "https", "mailto", "tel")

GALLERY_MAX_IMAGES = 30

RICH_TEXT_MAX_HTML = 30_000
RICH_TEXT_MAX_TEXT = 10_000

IMAGE_ALIGNS = ("left", "center", "right")

GALLERY_LAYOUTS = ("grid", "carousel")
CAROUSEL_MIN_INTERVAL = 2
CAROUSEL_MAX_INTERVAL = 15
CAROUSEL_DEFAULT_INTERVAL = 5

# Data of a block whose module is disabled or removed: kept as is
MODULE_BLOCK_MAX_SIZE = 20_000

def is_safe_url(url):
    # Internal ("/contact/") or safe external link: never javascript:
    if url.startswith("/") and not url.startswith("//"):
        return True
    return urlparse(url).scheme in ALLOWED_URL_SCHEMES

FIELD_NAMES = {
    "text": "texte",
    "caption": "légende",
    "label": "texte du lien",
    "url": "lien",
}

def clean_text(block, key, max_length, required=True):
    name = FIELD_NAMES.get(key, key)
    value = block.get(key, "")
    if not isinstance(value, str):
        raise BlockError(f"Le champ « {name} » doit être un texte.")
    value = value.strip()
    if required and not value:
        raise BlockError(f"Le champ « {name} » est obligatoire.")
    if len(value) > max_length:
        raise BlockError(f"Le champ « {name} » dépasse {max_length} caractères.")
    return value

def clean_paragraph_html(value):
    if not isinstance(value, str):
        raise BlockError("Le champ « texte » doit être un texte.")
    if len(value) > RICH_TEXT_MAX_HTML * 2:
        raise BlockError("Le texte est trop long.")
    html, text_length = clean_rich_text(value, is_safe_url)
    if text_length == 0:
        raise BlockError("Le champ « texte » est obligatoire.")
    if text_length > RICH_TEXT_MAX_TEXT or len(html) > RICH_TEXT_MAX_HTML:
        raise BlockError(f"Le champ « texte » dépasse {RICH_TEXT_MAX_TEXT} caractères.")
    return html

def clean_gallery_captions(captions, media):
    # { "<media id>": "caption" }, only for images of the gallery
    if not isinstance(captions, dict):
        raise BlockError("Descriptions de la galerie invalides.")
    cleaned = {}
    for media_id in media:
        caption = captions.get(str(media_id), "")
        if not isinstance(caption, str):
            raise BlockError("La description d'une image doit être un texte.")
        caption = caption.strip()
        if len(caption) > 255:
            raise BlockError("La description d'une image dépasse 255 caractères.")
        if caption:
            cleaned[str(media_id)] = caption
    return cleaned

def clean_gallery_layout(block):
    # Grid without settings (pre-0.9 galleries); carousel with its options
    layout = block.get("layout", "grid")
    if layout not in GALLERY_LAYOUTS:
        raise BlockError("Une galerie s'affiche en grille ou en carrousel.")
    if layout == "grid":
        return {}
    autoplay = block.get("autoplay", False)
    if not isinstance(autoplay, bool):
        raise BlockError("Défilement automatique invalide.")
    interval = block.get("interval", CAROUSEL_DEFAULT_INTERVAL)
    if not isinstance(interval, int) or isinstance(interval, bool) or not CAROUSEL_MIN_INTERVAL <= interval <= CAROUSEL_MAX_INTERVAL:
        raise BlockError(f"Une image du carrousel reste de {CAROUSEL_MIN_INTERVAL} à {CAROUSEL_MAX_INTERVAL} secondes.")
    return {"layout": "carousel", "autoplay": autoplay, "interval": interval}

def clean_media_id(value):
    if not isinstance(value, int) or isinstance(value, bool):
        raise BlockError("Choisissez une image.")
    return value

IMAGE_MIN_WIDTH = 10
IMAGE_MAX_WIDTH = 100

def clean_image_width(value):
    if not isinstance(value, int) or isinstance(value, bool) or not IMAGE_MIN_WIDTH <= value <= IMAGE_MAX_WIDTH:
        raise BlockError(f"La largeur d'une image va de {IMAGE_MIN_WIDTH} à {IMAGE_MAX_WIDTH} %.")
    return value

def clean_document_id(value):
    if not isinstance(value, int) or isinstance(value, bool):
        raise BlockError("Choisissez un document PDF.")
    return value

def parse_video(url):
    # (platform, id) for a YouTube or Vimeo video, else None
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    parts = [part for part in parsed.path.split("/") if part]

    if host in ("youtube.com", "youtube-nocookie.com"):
        if parts[:1] == ["watch"]:
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(parts) == 2 and parts[0] in ("embed", "shorts", "live"):
            video_id = parts[1]
        else:
            return None
        return ("youtube", video_id) if YOUTUBE_ID.match(video_id) else None

    if host == "youtu.be" and len(parts) == 1:
        return ("youtube", parts[0]) if YOUTUBE_ID.match(parts[0]) else None

    if host == "vimeo.com" and len(parts) == 1:
        return ("vimeo", parts[0]) if VIMEO_ID.match(parts[0]) else None

    if host == "player.vimeo.com" and len(parts) == 2 and parts[0] == "video":
        return ("vimeo", parts[1]) if VIMEO_ID.match(parts[1]) else None

    return None

def video_links(provider, video_id):
    # Privacy-friendly players, loaded only after the visitor clicks
    if provider == "youtube":
        return {
            "provider_name": "YouTube",
            "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}?autoplay=1",
            "watch_url": f"https://www.youtube.com/watch?v={video_id}",
        }
    return {
        "provider_name": "Vimeo",
        "embed_url": f"https://player.vimeo.com/video/{video_id}?autoplay=1&dnt=1",
        "watch_url": f"https://vimeo.com/{video_id}",
    }

def clean_block(block, allowed_types=BLOCK_TYPES):
    if not isinstance(block, dict):
        raise BlockError("Bloc invalide.")

    block_type = block.get("type")
    block_id = str(block.get("id", ""))[:64]

    if block_type in BLOCK_TYPES and block_type not in allowed_types:
        where = "une section" if allowed_types is SECTION_BLOCK_TYPES else "une colonne"
        raise BlockError(f"Ce bloc ne peut pas être placé dans {where}.")

    if isinstance(block_type, str) and "." in block_type:
        return clean_module_block(block, block_id, in_column=allowed_types is COLUMN_BLOCK_TYPES)

    if block_type == "heading":
        level = block.get("level", 2)
        if level not in (2, 3):
            raise BlockError("Un titre est de niveau 2 ou 3.")
        return {"id": block_id, "type": "heading", "level": level, "text": clean_text(block, "text", 255)}

    if block_type == "paragraph":
        # Plain text before 0.9, HTML since (format "html")
        if block.get("format") == "html":
            return {"id": block_id, "type": "paragraph", "format": "html", "text": clean_paragraph_html(block.get("text", ""))}
        return {"id": block_id, "type": "paragraph", "text": clean_text(block, "text", 10000)}

    if block_type == "image":
        cleaned = {
            "id": block_id,
            "type": "image",
            "media": clean_media_id(block.get("media")),
            "caption": clean_text(block, "caption", 255, required=False)
        }
        # Without a width (pre-0.6 images), the image keeps its natural size
        if block.get("width") is not None:
            cleaned["width"] = clean_image_width(block["width"])
        align = block.get("align", "left")
        if align not in IMAGE_ALIGNS:
            raise BlockError("Une image s'ancre à gauche, au centre ou à droite.")
        if align != "left":
            cleaned["align"] = align
        return cleaned

    if block_type == "gallery":
        media = block.get("media", [])
        if not isinstance(media, list) or not media:
            raise BlockError("Une galerie contient au moins une image.")
        if len(media) > GALLERY_MAX_IMAGES:
            raise BlockError(f"Une galerie contient au plus {GALLERY_MAX_IMAGES} images.")
        media = [clean_media_id(media_id) for media_id in media]
        cleaned = {"id": block_id, "type": "gallery", "media": media}
        captions = clean_gallery_captions(block.get("captions", {}), media)
        if captions:
            cleaned["captions"] = captions
        cleaned.update(clean_gallery_layout(block))
        return cleaned

    if block_type == "button":
        url = clean_text(block, "url", 500)
        if not is_safe_url(url):
            raise BlockError("Le lien du bouton doit commencer par /, http://, https://, mailto: ou tel:.")
        return {"id": block_id, "type": "button", "label": clean_text(block, "label", 100), "url": url}

    if block_type == "contact_form":
        return {"id": block_id, "type": "contact_form"}

    if block_type == "columns":
        columns = block.get("columns")
        if not isinstance(columns, list) or len(columns) not in COLUMN_COUNTS:
            raise BlockError("Un bloc colonnes contient 2 ou 3 colonnes.")
        cleaned = []
        for number, column in enumerate(columns, start=1):
            if not isinstance(column, list) or len(column) > COLUMN_MAX_BLOCKS:
                raise BlockError(f"La colonne {number} contient au plus {COLUMN_MAX_BLOCKS} blocs.")
            try:
                cleaned.append([clean_block(child, COLUMN_BLOCK_TYPES) for child in column])
            except BlockError as error:
                raise BlockError(f"colonne {number} : {error}")
        return {"id": block_id, "type": "columns", "columns": cleaned}

    if block_type == "section":
        return clean_section(block, block_id)

    if block_type == "video":
        url = clean_text(block, "url", 500)
        if parse_video(url) is None:
            raise BlockError("Collez le lien d'une vidéo YouTube ou Vimeo.")
        return {"id": block_id, "type": "video", "url": url, "caption": clean_text(block, "caption", 255, required=False)}

    if block_type == "file":
        return {
            "id": block_id,
            "type": "file",
            "document": clean_document_id(block.get("document")),
            "label": clean_text(block, "label", 255, required=False)
        }

    raise BlockError(f"Type de bloc inconnu : {block_type}.")

def clean_section(block, block_id):
    children = block.get("blocks", [])
    if not isinstance(children, list) or len(children) > SECTION_MAX_BLOCKS:
        raise BlockError(f"Une section contient au plus {SECTION_MAX_BLOCKS} blocs.")
    cleaned_children = []
    for number, child in enumerate(children, start=1):
        try:
            cleaned_children.append(clean_block(child, SECTION_BLOCK_TYPES))
        except BlockError as error:
            raise BlockError(f"section, bloc {number} : {error}")
    cleaned = {"id": block_id, "type": "section", "blocks": cleaned_children}

    # Default settings are not stored
    width = block.get("width", "boxed")
    if width not in SECTION_WIDTHS:
        raise BlockError("Une section prend la largeur de la page, ou toute la largeur de l'écran.")
    if width != "boxed":
        cleaned["width"] = width

    background = block.get("background")
    if background is not None:
        if not isinstance(background, str) or not HEX_COLOR.match(background):
            raise BlockError("La couleur de fond d'une section s'écrit #RRGGBB.")
        cleaned["background"] = background.lower()

    if block.get("background_media") is not None:
        cleaned["background_media"] = clean_media_id(block["background_media"])
        overlay = block.get("overlay", 0)
        if not isinstance(overlay, int) or isinstance(overlay, bool) or not 0 <= overlay <= SECTION_MAX_OVERLAY:
            raise BlockError(f"Le voile sur l'image de fond va de 0 à {SECTION_MAX_OVERLAY} %.")
        if overlay:
            cleaned["overlay"] = overlay

    text = block.get("text", "auto")
    if text not in SECTION_TEXTS:
        raise BlockError("Le texte d'une section est automatique, clair ou foncé.")
    if text != "auto":
        cleaned["text"] = text

    padding = block.get("padding", "medium")
    if padding not in SECTION_PADDINGS:
        raise BlockError("Espacement de section invalide.")
    if padding != "medium":
        cleaned["padding"] = padding
    return cleaned

def section_text_color(block, has_image):
    # Chosen color, else the most readable on the background, else light on a veiled image
    text = block.get("text", "auto")
    if text == "light":
        return "#ffffff"
    if text == "dark":
        return "#000000"
    if block.get("background"):
        return readable_text_on(block["background"])
    if has_image and block.get("overlay", 0) >= 30:
        return "#ffffff"
    return ""

def clean_module_block(block, block_id, in_column):
    # "<module>.<block>": the module validates its own data
    data = block.get("data", {})
    if not isinstance(data, dict):
        raise BlockError("Bloc de module invalide.")

    found = module_blocks().get(block["type"])
    if found is None or found[0] not in enabled_module_names():
        # Disabled or removed module: the block stays in the page, hidden, and returns with the module
        if len(json.dumps(data)) > MODULE_BLOCK_MAX_SIZE:
            raise BlockError("Les données de ce bloc sont trop volumineuses.")
        return {"id": block_id, "type": block["type"], "data": data}

    _, module_block = found
    if in_column and not module_block.in_columns:
        raise BlockError("Ce bloc ne peut pas être placé dans une colonne.")
    cleaned = module_block.clean(data)
    if not isinstance(cleaned, dict):
        raise BlockError("Le module a renvoyé des données invalides pour ce bloc.")
    return {"id": block_id, "type": block["type"], "data": cleaned}

def clean_blocks(blocks):
    if not isinstance(blocks, list):
        raise BlockError("Le contenu doit être une liste de blocs.")

    cleaned = []
    for index, block in enumerate(blocks, start=1):
        try:
            cleaned.append(clean_block(block))
        except BlockError as error:
            raise BlockError(f"Bloc {index} : {error}")

    media_ids = used_ids(cleaned, "media")
    if media_ids - set(Media.objects.filter(pk__in=media_ids).values_list("pk", flat=True)):
        raise BlockError("Certaines images n'existent plus dans la médiathèque.")

    document_ids = used_ids(cleaned, "document")
    if document_ids - set(Document.objects.filter(pk__in=document_ids).values_list("pk", flat=True)):
        raise BlockError("Certains documents n'existent plus dans la médiathèque.")

    return cleaned

def walk_blocks(blocks):
    for block in blocks:
        yield block
        if block["type"] == "columns":
            for column in block["columns"]:
                yield from walk_blocks(column)
        elif block["type"] == "section":
            yield from walk_blocks(block["blocks"])

def used_ids(blocks, kind):
    ids = set()
    for block in walk_blocks(blocks):
        if kind == "media" and block["type"] == "image":
            ids.add(block["media"])
        elif kind == "media" and block["type"] == "gallery":
            ids.update(block["media"])
        elif kind == "media" and block["type"] == "section" and block.get("background_media"):
            ids.add(block["background_media"])
        elif kind == "document" and block["type"] == "file":
            ids.add(block["document"])
    return ids

def used_media_ids(blocks):
    return used_ids(blocks, "media")

def display_module_block(block, enabled):
    found = module_blocks().get(block["type"])
    if found is None or found[0] not in enabled:
        return None
    module, module_block = found
    data = module_block.display(block["data"]) if module_block.display else block["data"]
    if data is None:
        return None
    return {**block, "module": module, "data": data, "module_template": module_block.template}

def display_block(block, media, documents, enabled=frozenset()):
    # Block ready for the template, or None if there's nothing left to show
    if "." in block["type"]:
        return display_module_block(block, enabled)
    if block["type"] == "image":
        if block["media"] not in media:
            return None
        return {**block, "media": media[block["media"]]}

    if block["type"] == "gallery":
        captions = block.get("captions", {})
        items = [
            {"image": media[media_id], "caption": captions.get(str(media_id), "")}
            for media_id in block["media"] if media_id in media
        ]
        if not items:
            return None
        # Bootstrap controls target the carousel with a CSS selector
        dom_id = "cms-carousel-" + re.sub(r"[^A-Za-z0-9_-]", "", block["id"])
        return {**block, "items": items, "dom_id": dom_id, "interval_ms": block.get("interval", CAROUSEL_DEFAULT_INTERVAL) * 1000}

    if block["type"] == "paragraph" and block.get("format") == "html":
        # Cleaned on save; cleaned again in case the content came from elsewhere
        html, _ = clean_rich_text(block["text"], is_safe_url)
        return {**block, "html": html}

    if block["type"] == "file":
        if block["document"] not in documents:
            return None
        return {**block, "document": documents[block["document"]]}

    if block["type"] == "video":
        video = parse_video(block["url"])
        return {**block, **video_links(*video)} if video else None

    if block["type"] == "section":
        image = media.get(block.get("background_media"))
        children = [child for child in (display_block(child, media, documents, enabled) for child in block["blocks"]) if child]
        return {
            **block,
            "blocks": children,
            "width": block.get("width", "boxed"),
            "padding": block.get("padding", "medium"),
            "background_image": image,
            "overlay_ratio": f"{block.get('overlay', 0) / 100:.2f}" if image else "",
            "text_color": section_text_color(block, image is not None),
        }

    if block["type"] == "columns":
        columns = [
            [child for child in (display_block(child, media, documents, enabled) for child in column) if child]
            for column in block["columns"]
        ]
        return {**block, "columns": columns, "count": len(columns)}

    return block

def blocks_for_display(blocks):
    # Swaps image and document ids for objects (one query each)
    media = Media.objects.in_bulk(used_ids(blocks, "media"))
    documents = Document.objects.in_bulk(used_ids(blocks, "document"))
    has_module_blocks = any("." in block["type"] for block in walk_blocks(blocks))
    enabled = enabled_module_names() if has_module_blocks else frozenset()
    displayed = []
    for block in blocks:
        block = display_block(block, media, documents, enabled)
        if block:
            displayed.append(block)
    return displayed
