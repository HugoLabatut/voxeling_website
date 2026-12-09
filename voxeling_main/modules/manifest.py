"""
-> Gestionara - manifest.py
-> Module manifest reading and validation
-> Copyright (c) Voxeling. All rights reserved.
"""

import json
import re
from pathlib import Path

MANIFEST_FILE = "manifest.json"
MODULE_NAME = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
CODENAME = re.compile(r"^[a-z][a-z0-9_]{1,59}$")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
REQUIRED_FIELDS = ("name", "label", "version", "author", "description", "gestionara")
ROLE_GROUPS = ("Employee", "Reviewer", "Publisher")

class ManifestError(ValueError):
    pass

def parse_version(version):
    return tuple(int(part) for part in version.split("."))

def read_manifest(module_path):
    path = Path(module_path) / MANIFEST_FILE
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ManifestError(f"{path} est introuvable.")
    except json.JSONDecodeError as error:
        raise ManifestError(f"{path} n'est pas un JSON valide : {error}.")
    return validate_manifest(manifest, Path(module_path).name)

def validate_manifest(manifest, folder_name):
    if not isinstance(manifest, dict):
        raise ManifestError("Le manifeste doit être un objet JSON.")

    missing = [field for field in REQUIRED_FIELDS if not isinstance(manifest.get(field), str) or not manifest[field].strip()]
    if missing:
        raise ManifestError(f"Champs manquants dans le manifeste : {', '.join(missing)}.")

    if not MODULE_NAME.match(manifest["name"]):
        raise ManifestError("Le nom du module s'écrit en minuscules, chiffres et _ (2 à 40 caractères).")
    if manifest["name"] != folder_name:
        raise ManifestError(f"Le nom « {manifest['name']} » doit être celui du dossier « {folder_name} ».")
    for field in ("version", "gestionara"):
        if not VERSION.match(manifest[field]):
            raise ManifestError(f"« {field} » s'écrit MAJEUR.MINEUR.CORRECTIF, par exemple 1.0.0.")

    dependencies = manifest.setdefault("dependencies", [])
    if not isinstance(dependencies, list) or not all(isinstance(name, str) and MODULE_NAME.match(name) for name in dependencies):
        raise ManifestError("« dependencies » est une liste de noms de modules.")

    permissions = manifest.setdefault("permissions", [])
    if not isinstance(permissions, list):
        raise ManifestError("« permissions » est une liste.")
    codenames = set()
    for permission in permissions:
        if not isinstance(permission, dict) or not CODENAME.match(str(permission.get("codename", ""))):
            raise ManifestError("Chaque permission a un « codename » en minuscules, chiffres et _.")
        if not isinstance(permission.get("label"), str) or not permission["label"].strip():
            raise ManifestError(f"La permission « {permission['codename']} » n'a pas de « label ».")
        groups = permission.setdefault("default_groups", [])
        if not isinstance(groups, list) or any(group not in ROLE_GROUPS for group in groups):
            raise ManifestError(f"« default_groups » ne contient que : {', '.join(ROLE_GROUPS)}.")
        if permission["codename"] in codenames:
            raise ManifestError(f"La permission « {permission['codename']} » est déclarée deux fois.")
        codenames.add(permission["codename"])

    return manifest
