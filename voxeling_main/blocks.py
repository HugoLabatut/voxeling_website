from urllib.parse import urlparse

from .models import Media

# Blocs que l'éditeur de pages sait produire et que le site sait afficher
BLOCK_TYPES = ("heading", "paragraph", "image", "gallery", "button", "contact_form")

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
    "label": "texte du bouton",
    "url": "lien du bouton",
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

def clean_block(block):
    if not isinstance(block, dict):
        raise BlockError("Bloc invalide.")

    block_type = block.get("type")
    block_id = str(block.get("id", ""))[:64]

    if block_type == "heading":
        level = block.get("level", 2)
        if level not in (2, 3):
            raise BlockError("Un titre est de niveau 2 ou 3.")
        return {"id": block_id, "type": "heading", "level": level, "text": clean_text(block, "text", 255)}

    if block_type == "paragraph":
        return {"id": block_id, "type": "paragraph", "text": clean_text(block, "text", 10000)}

    if block_type == "image":
        return {
            "id": block_id,
            "type": "image",
            "media": clean_media_id(block.get("media")),
            "caption": clean_text(block, "caption", 255, required=False)
        }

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

    missing = used_media_ids(cleaned) - set(Media.objects.filter(pk__in=used_media_ids(cleaned)).values_list("pk", flat=True))
    if missing:
        raise BlockError("Certaines images n'existent plus dans la médiathèque.")

    return cleaned

def used_media_ids(blocks):
    ids = set()
    for block in blocks:
        if block["type"] == "image":
            ids.add(block["media"])
        elif block["type"] == "gallery":
            ids.update(block["media"])
    return ids

def blocks_for_display(blocks):
    # Remplace les identifiants d'images par les objets Media (une seule requête)
    media = Media.objects.in_bulk(used_media_ids(blocks))
    displayed = []
    for block in blocks:
        if block["type"] == "image":
            if block["media"] not in media:
                continue
            block = {**block, "media": media[block["media"]]}
        elif block["type"] == "gallery":
            images = [media[media_id] for media_id in block["media"] if media_id in media]
            if not images:
                continue
            block = {**block, "media": images}
        displayed.append(block)
    return displayed
