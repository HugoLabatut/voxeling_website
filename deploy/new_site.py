#!/usr/bin/env python3
"""Prépare un nouveau site Gestionara : .env avec ses clés, et configurations systemd, nginx et cron.

Sans dépendance (bibliothèque standard), à lancer depuis le dossier du projet :

    python3 deploy/new_site.py --domain gite-des-pins.fr

Voir docs/installation.md.
"""

import argparse
import base64
import os
import re
import secrets
import sys
import zlib
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TEMPLATES = Path(__file__).resolve().parent / "templates"
BUILD = Path(__file__).resolve().parent / "build"

SITE_NAME = re.compile(r"^[a-z][a-z0-9-]{1,30}$")
DOMAIN = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")

def site_from_domain(domain):
    # gite-des-pins.fr -> gite-des-pins
    return re.sub(r"[^a-z0-9-]", "-", domain.split(".")[0])[:31].strip("-")

def fernet_key():
    # Même format que Fernet.generate_key() : 32 octets aléatoires en base64 URL
    return base64.urlsafe_b64encode(os.urandom(32)).decode()

def stagger(site, period):
    # Minute de départ propre au site, stable d'une génération à l'autre
    offset = zlib.crc32(site.encode()) % period
    return f"{offset}-59/{period}"

def env_values(site, hosts, static_root, media_root):
    database = site.replace("-", "_")
    return {
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(50),
        "DEBUG_STATE": "false",
        "ALLOWED_HOSTS": ",".join(hosts),
        "DB_NAME": database,
        "DB_USER": database,
        "DB_PASSWORD": secrets.token_urlsafe(24),
        "STATIC_ROOT": static_root,
        "MEDIA_ROOT": media_root,
        "GESTIONARA_ENCRYPTION_KEY": fernet_key(),
        "GESTIONARA_SITE": site,
    }

def write_env(path, values):
    # Copie de .env.example, avec les valeurs générées ; les autres restent à remplir
    lines = []
    seen = set()
    for line in (PROJECT / ".env.example").read_text().splitlines():
        name = line.split("=", 1)[0] if "=" in line and not line.startswith("#") else None
        if name in values:
            lines.append(f"{name}={values[name]}")
            seen.add(name)
        else:
            lines.append(line)
    for name, value in values.items():
        if name not in seen:
            lines.append(f"{name}={value}")
    # Lisible par l'utilisateur du site seulement
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as env_file:
        env_file.write("\n".join(lines) + "\n")

def render(template, values):
    text = (TEMPLATES / template).read_text()
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    missing = re.findall(r"\{\{([A-Z_]+)\}\}", text)
    if missing:
        raise SystemExit(f"Modèle {template} : valeur manquante pour {', '.join(sorted(set(missing)))}.")
    return text

def main(argv=None):
    parser = argparse.ArgumentParser(description="Prépare un nouveau site Gestionara.")
    parser.add_argument("--domain", required=True, help="Domaine principal du site, sans www : gite-des-pins.fr")
    parser.add_argument("--site", help="Nom court du site (utilisateur Unix, base, service) ; par défaut tiré du domaine.")
    parser.add_argument("--app-dir", help="Dossier du projet sur le serveur ; par défaut /srv/<site>/app.")
    parser.add_argument("--no-www", action="store_true", help="Ne pas servir aussi www.<domaine>.")
    parser.add_argument("--env", default=str(PROJECT / ".env"), help="Fichier .env à créer (jamais écrasé).")
    args = parser.parse_args(argv)

    domain = args.domain.strip().lower().removeprefix("www.")
    if not DOMAIN.match(domain):
        parser.error(f"« {args.domain} » n'est pas un nom de domaine.")
    site = args.site or site_from_domain(domain)
    if not SITE_NAME.match(site):
        parser.error(f"« {site} » : nom court en minuscules, chiffres et tirets (2 à 31 caractères), commençant par une lettre.")

    hosts = [domain] if args.no_www else [domain, f"www.{domain}"]
    app_dir = args.app_dir or f"/srv/{site}/app"
    static_root = f"/var/www/{site}/static"
    media_root = f"/var/www/{site}/media"

    env_path = Path(args.env)
    if env_path.exists():
        print(f"{env_path} existe déjà : il n'est pas modifié.")
    else:
        write_env(env_path, env_values(site, hosts, static_root, media_root))
        print(f"{env_path} créé (droits 600), avec ses clés. À compléter : SMTP_*, EMAIL_HOST_USER, QONTO_*.")

    placeholders = {
        "SITE": site,
        "DOMAIN": domain,
        "APP_DIR": app_dir,
        "STATIC_ROOT": static_root,
        "MEDIA_ROOT": media_root,
        "SERVER_NAMES": " ".join(hosts),
        "CERTBOT_DOMAINS": " ".join(f"-d {host}" for host in hosts),
        "INVOICING_MINUTES": stagger(site, 15),
        "MODULES_MINUTES": stagger(site, 5),
        "STATS_MINUTE": str(zlib.crc32(site.encode()) % 60),
    }
    output = BUILD / site
    output.mkdir(parents=True, exist_ok=True)
    for template in ("gunicorn.service", "nginx.conf", "crontab"):
        (output / template).write_text(render(template, placeholders))
    print(f"Configurations écrites dans {output} : gunicorn.service, nginx.conf, crontab.")
    print("Suite : docs/installation.md, « Nouveau site ».")
    return 0

if __name__ == "__main__":
    sys.exit(main())
