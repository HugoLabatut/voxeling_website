import re
from urllib.parse import parse_qs, urlparse

from .models import Media, Document

# Blocs que l'éditeur de pages sait produire et que le site sait afficher
BLOCK_TYPES = ("heading", "paragraph", "image", "gallery", "button", "contact_form", "columns", "video", "file")

# Ce qu'une colonne peut contenir : pas de colonnes dans des colonnes, ni de formulaire
COLUMN_BLOCK_TYPES = ("heading", "paragraph", "image", "gallery", "button", "video", "file")
COLUMN_COUNTS = (2, 3)
COLUMN_MAX_BLOCKS = 20

YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
VIMEO_ID = re.compile(r"^[0-9]{1,12}$")

ALLOWED_URL_SCHEMES = ("http", "https", "mailto", "tel")

GALLERY_MAX_IMAGES = 30

class BlockError(ValueError):
    pass

def is_safe_url(url):
    # Lien interne ("/contact/") ou externe sûr : jamais de javascript:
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

def clean_media_id(value):
    if not isinstance(value, int) or isinstance(value, bool):
        raise BlockError("Choisissez une image.")
    return value

IMAGE_MIN_WIDTH = 10
IMAGE_MAX_WIDTH = 100

def clean_image_width(value):
    # Largeur de l'image en pourcentage de la place disponible
    if not isinstance(value, int) or isinstance(value, bool) or not IMAGE_MIN_WIDTH <= value <= IMAGE_MAX_WIDTH:
        raise BlockError(f"La largeur d'une image va de {IMAGE_MIN_WIDTH} à {IMAGE_MAX_WIDTH} %.")
    return value

def clean_document_id(value):
    if not isinstance(value, int) or isinstance(value, bool):
        raise BlockError("Choisissez un document PDF.")
    return value

def parse_video(url):
    # Renvoie (plateforme, identifiant) pour une vidéo YouTube ou Vimeo, sinon None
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
    # Lecteurs sans cookie de suivi, chargés seulement après le clic du visiteur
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
        raise BlockError("Ce bloc ne peut pas être placé dans une colonne.")

    if block_type == "heading":
        level = block.get("level", 2)
        if level not in (2, 3):
            raise BlockError("Un titre est de niveau 2 ou 3.")
        return {"id": block_id, "type": "heading", "level": level, "text": clean_text(block, "text", 255)}

    if block_type == "paragraph":
        return {"id": block_id, "type": "paragraph", "text": clean_text(block, "text", 10000)}

    if block_type == "image":
        cleaned = {
            "id": block_id,
            "type": "image",
            "media": clean_media_id(block.get("media")),
            "caption": clean_text(block, "caption", 255, required=False)
        }
        # Sans largeur (images d'avant la v0.6), l'image garde sa taille naturelle
        if block.get("width") is not None:
            cleaned["width"] = clean_image_width(block["width"])
        return cleaned

    if block_type == "gallery":
        media = block.get("media", [])
        if not isinstance(media, list) or not media:
            raise BlockError("Une galerie contient au moins une image.")
        if len(media) > GALLERY_MAX_IMAGES:
            raise BlockError(f"Une galerie contient au plus {GALLERY_MAX_IMAGES} images.")
        return {"id": block_id, "type": "gallery", "media": [clean_media_id(media_id) for media_id in media]}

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
    # Tous les blocs, y compris ceux rangés dans des colonnes
    for block in blocks:
        yield block
        if block["type"] == "columns":
            for column in block["columns"]:
                yield from walk_blocks(column)

def used_ids(blocks, kind):
    ids = set()
    for block in walk_blocks(blocks):
        if kind == "media" and block["type"] == "image":
            ids.add(block["media"])
        elif kind == "media" and block["type"] == "gallery":
            ids.update(block["media"])
        elif kind == "document" and block["type"] == "file":
            ids.add(block["document"])
    return ids

def used_media_ids(blocks):
    return used_ids(blocks, "media")

def display_block(block, media, documents):
    # Bloc prêt pour le gabarit, ou None s'il n'a plus rien à afficher
    if block["type"] == "image":
        if block["media"] not in media:
            return None
        return {**block, "media": media[block["media"]]}

    if block["type"] == "gallery":
        images = [media[media_id] for media_id in block["media"] if media_id in media]
        return {**block, "media": images} if images else None

    if block["type"] == "file":
        if block["document"] not in documents:
            return None
        return {**block, "document": documents[block["document"]]}

    if block["type"] == "video":
        video = parse_video(block["url"])
        return {**block, **video_links(*video)} if video else None

    if block["type"] == "columns":
        columns = [
            [child for child in (display_block(child, media, documents) for child in column) if child]
            for column in block["columns"]
        ]
        return {**block, "columns": columns, "count": len(columns)}

    return block

def blocks_for_display(blocks):
    # Remplace les identifiants d'images et de documents par les objets (une requête chacun)
    media = Media.objects.in_bulk(used_ids(blocks, "media"))
    documents = Document.objects.in_bulk(used_ids(blocks, "document"))
    displayed = []
    for block in blocks:
        block = display_block(block, media, documents)
        if block:
            displayed.append(block)
    return displayed
