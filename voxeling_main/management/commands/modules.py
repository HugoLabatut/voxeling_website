"""
-> Gestionara - modules.py
-> Command: module management and scheduled tasks
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.core.management.base import BaseCommand, CommandError

from voxeling_main.modules.registry import get_module, module_configs
from voxeling_main.modules.sync import sync_modules, uninstall_module
from voxeling_main.modules.tasks import run_due_tasks

class Command(BaseCommand):
    help = "Modules de Gestionara : liste, synchronisation, tâches planifiées, désinstallation."

    def add_arguments(self, parser):
        actions = parser.add_subparsers(dest="action", required=True)
        actions.add_parser("list", help="Modules installés, version et état.")
        actions.add_parser("sync", help="Enregistre les modules et leurs permissions (fait aussi par migrate).")
        actions.add_parser("run-tasks", help="Lance les tâches planifiées dues (cron toutes les 5 minutes).")
        uninstall = actions.add_parser("uninstall", help="Supprime les tables et l'état d'un module.")
        uninstall.add_argument("name")
        uninstall.add_argument("--export", metavar="FICHIER", help="Sauvegarde d'abord les données du module (JSON loaddata).")
        uninstall.add_argument("--no-export", action="store_true", help="Supprime sans sauvegarde.")

    def handle(self, *args, **options):
        getattr(self, options["action"].replace("-", "_"))(options)

    def list(self, options):
        from voxeling_main.models import InstalledModule
        states = {module.name: module for module in InstalledModule.objects.all()}
        if not module_configs():
            self.stdout.write("Aucun module installé (GESTIONARA_MODULES est vide).")
        for config in module_configs():
            state = states.get(config.module_name)
            status = "non enregistré, lancez migrate" if state is None else ("activé" if state.enabled else "désactivé")
            version = config.manifest["version"] if config.manifest else "?"
            self.stdout.write(f"{config.module_name} {version} : {status}")

    def sync(self, options):
        for installed, created in sync_modules():
            self.stdout.write(f"{installed.name} {installed.version} : {'installé' if created else 'à jour'}")

    def run_tasks(self, options):
        for module, task, success in run_due_tasks():
            self.stdout.write(f"{module}.{task} : {'ok' if success else 'échec (voir les journaux)'}")

    def uninstall(self, options):
        config = get_module(options["name"])
        if config is None:
            raise CommandError(f"« {options['name']} » n'est pas dans GESTIONARA_MODULES : le code du module est nécessaire pour le désinstaller.")
        if not options["export"] and not options["no_export"]:
            raise CommandError("Choisissez --export FICHIER (recommandé) ou --no-export.")
        uninstall_module(config, options["export"])
        if options["export"]:
            self.stdout.write(f"Données sauvegardées dans {options['export']}.")
        self.stdout.write(
            f"Module « {config.module_name} » désinstallé. Retirez-le de GESTIONARA_MODULES, puis redémarrez le site."
        )
