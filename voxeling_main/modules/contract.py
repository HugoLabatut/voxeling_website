from dataclasses import dataclass
from datetime import timedelta
from typing import Callable

# Contrat d'un module : ce qu'il déclare pour s'accrocher à Gestionara.
# Ce fichier n'importe aucun modèle : les modules le lisent pendant le chargement de Django.

class BlockError(ValueError):
    # Erreur de contenu d'un bloc : le message s'affiche tel quel dans Gestionara
    pass

@dataclass(frozen=True)
class ModuleBlock:
    # Bloc ajouté à l'éditeur de pages. Son type complet est "<module>.<name>".
    name: str
    label: str
    template: str
    # Reçoit les données envoyées par l'éditeur ; renvoie des données propres ou lève BlockError
    clean: Callable[[dict], dict]
    # Prépare les données pour le gabarit ; None : le bloc ne s'affiche pas
    display: Callable[[dict], dict | None] | None = None
    # Le bloc peut-il être rangé dans une colonne ?
    in_columns: bool = False

@dataclass(frozen=True)
class ModuleTask:
    # Tâche planifiée, lancée par "manage.py modules run-tasks" (cron toutes les 5 minutes)
    name: str
    run: Callable[[], object]
    every: timedelta
