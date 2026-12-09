"""
-> Gestionara - gestionara.py
-> Command: install and check a Gestionara site
-> Copyright (c) Voxeling. All rights reserved.
"""

import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import checks
from django.core.mail import get_connection
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from voxeling_main.invoicing.connectors import CONNECTORS
from voxeling_main.invoicing.crypto import encryption_ready
from voxeling_main.models import SiteIdentity, SiteStyle
from voxeling_main.version import GESTIONARA_VERSION

# Role groups (see README)
ROLE_GROUPS = ("Employee", "Reviewer", "Publisher")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
# HTTPS redirect is done by nginx (deploy/nginx.conf), not Django
IGNORED_DJANGO_CHECKS = {"security.W008"}

OK, WARNING, ERROR = "ok", "warning", "error"
SYMBOLS = {OK: "✓", WARNING: "!", ERROR: "✗"}

class Command(BaseCommand):
    help = "Installation et vérification d'un site Gestionara (voir docs/installation.md)."

    def add_arguments(self, parser):
        actions = parser.add_subparsers(dest="action", required=True)
        install = actions.add_parser("install", help="Base, rôles, nom du site, administrateur et fichiers statiques. Peut être relancée.")
        install.add_argument("--site-name", default="", help="Nom affiché du site (modifiable ensuite dans Gestionara).")
        install.add_argument("--no-input", action="store_true", help="Sans question : l'administrateur se crée ensuite avec createsuperuser.")
        doctor = actions.add_parser("doctor", help="Vérifie la configuration du site ; code de sortie 1 en cas d'erreur.")
        doctor.add_argument("--smtp", action="store_true", help="Teste aussi la connexion au serveur d'e-mails.")

    def handle(self, *args, **options):
        if options["action"] == "install":
            self.install(options["site_name"].strip(), interactive=not options["no_input"])
        self.doctor(smtp=options.get("smtp", False))

    # Each install step does nothing if already done

    def install(self, site_name, interactive):
        self.stdout.write(f"Installation de Gestionara {GESTIONARA_VERSION}")

        self.stdout.write("1. Base de données")
        call_command("migrate", interactive=False, verbosity=0)

        self.stdout.write("2. Rôles")
        for name in ROLE_GROUPS:
            Group.objects.get_or_create(name=name)

        self.stdout.write("3. Site")
        style = SiteStyle.load()
        if site_name:
            style.site_name = site_name[:60]
            style.save(update_fields=["site_name"])
        identity = SiteIdentity.load()
        if not identity.company_name and site_name:
            identity.company_name = site_name[:200]
            identity.save(update_fields=["company_name"])

        self.stdout.write("4. Administrateur")
        if get_user_model().objects.filter(is_superuser=True).exists():
            self.stdout.write("   Un administrateur existe déjà.")
        elif interactive:
            call_command("createsuperuser")
        else:
            self.stdout.write("   À créer : python manage.py createsuperuser")

        if settings.DEBUG:
            self.stdout.write("5. Fichiers statiques : inutile en développement (DEBUG_STATE=true)")
        else:
            self.stdout.write("5. Fichiers statiques")
            call_command("collectstatic", interactive=False, verbosity=0)
        self.stdout.write("")

    def doctor(self, smtp=False):
        results = []
        for check in (
            self.check_debug,
            self.check_hosts,
            self.check_secret_key,
            self.check_database,
            self.check_front,
            self.check_folders,
            self.check_theme,
            self.check_email,
            self.check_invoicing,
            self.check_site,
            self.check_django,
        ):
            results.extend(check())
        if smtp:
            results.extend(self.check_smtp())

        for level, message in results:
            style = {OK: self.style.SUCCESS, WARNING: self.style.WARNING, ERROR: self.style.ERROR}[level]
            self.stdout.write(style(f"{SYMBOLS[level]} {message}"))

        errors = sum(1 for level, _ in results if level == ERROR)
        warnings = sum(1 for level, _ in results if level == WARNING)
        self.stdout.write(f"\nGestionara {GESTIONARA_VERSION} : {errors} erreur(s), {warnings} avertissement(s).")
        if errors:
            raise CommandError("Le site n'est pas prêt : corrigez les erreurs (✗) ci-dessus.")

    def check_debug(self):
        if settings.DEBUG:
            return [(WARNING, "DEBUG_STATE=true : mode développement, jamais en production.")]
        return [(OK, "Mode production (DEBUG_STATE=false).")]

    def check_hosts(self):
        public = [host for host in settings.ALLOWED_HOSTS if host not in LOCAL_HOSTS]
        if "*" in settings.ALLOWED_HOSTS:
            return [(ERROR, "ALLOWED_HOSTS accepte tous les domaines (*) : indiquez ceux du site.")]
        if not public:
            level = WARNING if settings.DEBUG else ERROR
            return [(level, "ALLOWED_HOSTS ne contient aucun domaine public : ajoutez ceux du site dans le .env.")]
        return [(OK, f"Domaines : {', '.join(public)}.")]

    def check_secret_key(self):
        key = settings.SECRET_KEY
        if len(key) < 50 or len(set(key)) < 5 or key.startswith("django-insecure-"):
            return [(ERROR, "DJANGO_SECRET_KEY est trop faible : générez-en une (deploy/new_site.py).")]
        return [(OK, "Clé secrète Django.")]

    def check_database(self):
        try:
            connection.ensure_connection()
        except Exception as error:
            return [(ERROR, f"Base de données injoignable : {error}")]
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            return [(ERROR, f"{len(pending)} migration(s) à appliquer : python manage.py migrate")]
        return [(OK, f"Base de données {connection.settings_dict['NAME']} à jour.")]

    def check_front(self):
        manifest = Path(settings.DJANGO_VITE["default"]["manifest_path"])
        if settings.DEBUG:
            return [(OK, "Gestionara servi par Vite (développement).")]
        if not manifest.exists():
            return [(ERROR, "Gestionara n'est pas construit : cd gestionara && pnpm install && pnpm build")]
        return [(OK, "Gestionara construit (gestionara/dist).")]

    def check_folders(self):
        results = []
        static_root = Path(settings.STATIC_ROOT)
        if not settings.DEBUG:
            if not static_root.is_dir() or not any(static_root.iterdir()):
                results.append((ERROR, f"Fichiers statiques absents de {static_root} : python manage.py collectstatic"))
            else:
                results.append((OK, f"Fichiers statiques dans {static_root}."))
        media_root = Path(settings.MEDIA_ROOT)
        try:
            media_root.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=media_root):
                pass
        except OSError:
            results.append((ERROR, f"Médiathèque : impossible d'écrire dans {media_root}."))
        else:
            results.append((OK, f"Médiathèque dans {media_root}."))
        return results

    def check_theme(self):
        theme = settings.GESTIONARA_THEME_DIR
        if theme is None:
            return [(OK, "Pages de connexion : design par défaut.")]
        if not theme.is_dir():
            return [(ERROR, f"GESTIONARA_THEME_DIR : le dossier {theme} n'existe pas.")]
        found = [name for name in ("templates", "static") if (theme / name).is_dir()]
        if not found:
            return [(WARNING, f"GESTIONARA_THEME_DIR : {theme} ne contient ni templates/ ni static/.")]
        return [(OK, f"Thème de l'installation : {theme} ({', '.join(found)}).")]

    def check_email(self):
        mailer = settings.MAILERS.get("default", {})
        smtp_host = mailer.get("OPTIONS", {}).get("host") if mailer.get("BACKEND", "").endswith("smtp.EmailBackend") else "local"
        if not settings.DEFAULT_FROM_EMAIL or not smtp_host:
            return [(ERROR, "E-mails non configurés (SMTP_HOST, EMAIL_HOST_USER) : formulaire de contact et mots de passe bloqués.")]
        return [(OK, f"E-mails envoyés par {settings.DEFAULT_FROM_EMAIL} (test : doctor --smtp).")]

    def check_smtp(self):
        try:
            mail_connection = get_connection(fail_silently=False)
            mail_connection.open()
            mail_connection.close()
        except Exception as error:
            return [(ERROR, f"Serveur d'e-mails injoignable : {error}")]
        return [(OK, "Connexion au serveur d'e-mails.")]

    def check_invoicing(self):
        if not settings.GESTIONARA_ENCRYPTION_KEY:
            return [(WARNING, "Facturation électronique indisponible : GESTIONARA_ENCRYPTION_KEY manque.")]
        if not encryption_ready():
            return [(ERROR, "GESTIONARA_ENCRYPTION_KEY est invalide : générez-la avec deploy/new_site.py ou invoicing generate-key.")]
        configured = [connector.label for connector in (connector_class() for connector_class in CONNECTORS.values()) if connector.is_configured()]
        if not configured:
            return [(OK, "Clé de chiffrement de la facturation."), (WARNING, "Aucune plateforme de facturation configurée (QONTO_CLIENT_ID...).")]
        return [(OK, f"Facturation électronique : {', '.join(configured)}.")]

    def check_site(self):
        results = []
        if not get_user_model().objects.filter(is_superuser=True).exists():
            results.append((ERROR, "Aucun administrateur : python manage.py createsuperuser"))
        style = SiteStyle.load()
        if style.site_name == SiteStyle._meta.get_field("site_name").default:
            results.append((WARNING, "Nom du site par défaut : à changer dans Gestionara, « Style du site »."))
        missing = SiteIdentity.load().missing_legal_fields()
        if missing:
            results.append((WARNING, f"Mentions légales incomplètes ({', '.join(missing)}) : Gestionara, « Identité du site »."))
        else:
            results.append((OK, f"Identité de « {style.site_name} » complète."))
        return results

    def check_django(self):
        # Django deployment checks (secure cookies, HSTS...)
        if settings.DEBUG:
            return []
        messages = [
            message for message in checks.run_checks(include_deployment_checks=True)
            if message.level >= checks.WARNING and message.id not in IGNORED_DJANGO_CHECKS
        ]
        if not messages:
            return [(OK, "Vérifications de sécurité de Django.")]
        return [
            (ERROR if message.level >= checks.ERROR else WARNING, f"Django {message.id} : {str(message.msg).splitlines()[0]}")
            for message in messages
        ]
