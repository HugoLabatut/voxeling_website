# Créer un module pour Gestionara

Guide du développeur · Gestionara 0.8 · Voxeling

Un module ajoute une fonction à un site géré par Gestionara : une page dans le back-office, un bloc dans l'éditeur de pages, une carte sur le tableau de bord, des pages publiques, des tâches planifiées. Ce guide décrit le contrat qu'un module doit respecter, pas à pas, à partir du module d'exemple livré avec Gestionara (`modules/exemple/`, des annonces à afficher sur le site).

Le même contrat sert aux modules développés sur mesure pour un client et aux futurs modules du magasin (v1.0).

## 1. Ce qu'est un module

Un module est un dossier `modules/<nom>/` qui contient deux parties :

| Partie | Rôle | Technologies |
| --- | --- | --- |
| Serveur | Modèles, migrations, API, pages publiques, blocs, tâches | Application Django (Django 6.1, Django REST Framework) |
| Front | Écrans dans Gestionara, aperçu des blocs dans l'éditeur, cartes du tableau de bord | React 19 + TypeScript, dans `front/` |

Trois états se succèdent :

1. **Présent** : le dossier est dans `modules/`. Son code ne s'exécute pas encore.
2. **Installé** : son nom est dans la variable d'environnement `GESTIONARA_MODULES` et `manage.py migrate` a créé ses tables et ses permissions.
3. **Activé** : un administrateur l'a activé dans Gestionara, écran « Modules ». Tant qu'il ne l'est pas, le module n'a ni API, ni pages publiques, ni entrée de menu, ni bloc dans l'éditeur.

La partie front d'un module se charge de deux façons :

- **Avec ses sources** (dossier `front/` présent) : elle est compilée avec Gestionara (`pnpm build`). C'est le mode du développement et des modules propres à un site.
- **Déjà compilée** (sans `front/`, avec `static/<nom>/front/index.js`) : Gestionara la charge dans le navigateur, sans rien reconstruire. C'est le mode des modules distribués (voir 10).

Dans les deux cas, un module ne s'affiche que s'il est installé et activé.

Côté serveur, un module n'importe de Gestionara que le paquet `gestionara_sdk` : lui seul reste stable d'une version à l'autre. Les noms internes (`voxeling_main`...) peuvent changer.

| Import | Contenu |
| --- | --- |
| `gestionara_sdk` | `ModuleConfig`, `ModuleBlock`, `BlockError`, `ModuleTask`, `module_permission`, `has_module_permission` |
| `gestionara_sdk.security` | `is_safe_url(url)`, `rate_limited(request, scope, limit, seconds)` |
| `gestionara_sdk.invoicing` | `create_draft_invoice`, `Invoice`, `InvoiceCustomer`, `InvoicingError` |

## 2. Démarrer à partir du module d'exemple

Le module d'exemple montre chaque point d'accroche en peu de lignes. Pour un nouveau module, ici `hebergement` :

```bash
cp -R modules/exemple modules/hebergement
rm -rf modules/hebergement/migrations/0001_initial.py modules/hebergement/static/exemple modules/hebergement/templates/exemple
mkdir -p modules/hebergement/static/hebergement modules/hebergement/templates/hebergement
```

Puis, dans le nouveau dossier :

1. Remplacer `exemple` par `hebergement` dans `manifest.json`, `apps.py` (`name = "modules.hebergement"`), les appels `module_permission("exemple", ...)`, `moduleApi('exemple')` et le `name` de `front/index.tsx`.
2. Écrire les modèles, puis générer la première migration (voir 5).
3. Ajouter `hebergement` à `GESTIONARA_MODULES` dans `.env` : `GESTIONARA_MODULES=hebergement`.
4. Lancer `python manage.py migrate`, puis activer le module dans Gestionara, écran « Modules ».

Le nom du module s'écrit en minuscules, chiffres et `_` (2 à 40 caractères) et doit être celui du dossier. Il sert partout : URL de l'API, adresse des pages publiques, préfixe des permissions et des blocs, nom des tables.

## 3. Arborescence d'un module

```text
modules/hebergement/
├── __init__.py
├── manifest.json          obligatoire : identité du module
├── apps.py                obligatoire : configuration Django
├── models.py              modèles du module
├── migrations/            migrations réversibles
├── serializers.py
├── views.py
├── urls.py                API (urlpatterns) et pages publiques (site_urlpatterns)
├── blocks.py              blocs de l'éditeur de pages (BLOCKS)
├── tasks.py               tâches planifiées (TASKS)
├── templates/hebergement/ gabarits : blocs et pages publiques
├── static/hebergement/
│   └── site.css           styles du module sur le site public
├── locale/                traductions des textes du serveur
├── tests.py
└── front/
    ├── index.tsx          obligatoire si le module a des écrans : defineModule(...)
    ├── types.ts
    ├── gestionara.css     styles des écrans dans Gestionara
    └── ...                pages, cartes, blocs
```

Seuls `manifest.json`, `apps.py` et `__init__.py` sont obligatoires. Un module sans `front/` n'a simplement pas d'écran dans Gestionara.

## 4. Le manifeste

`manifest.json` décrit le module. Il est lu au démarrage de Django ; une erreur empêche le site de démarrer (voir 15).

```json
{
    "name": "exemple",
    "label": "Annonces (exemple)",
    "version": "1.0.0",
    "author": "Voxeling",
    "description": "Module d'exemple : des annonces à afficher sur le site, avec une date de fin.",
    "gestionara": "0.7.0",
    "dependencies": [],
    "permissions": [
        {
            "codename": "gerer_annonces",
            "label": "Créer, modifier et supprimer les annonces",
            "default_groups": ["Employee"]
        }
    ]
}
```

| Champ | Obligatoire | Contenu |
| --- | --- | --- |
| `name` | oui | Nom du module, identique au dossier |
| `label` | oui | Nom affiché dans Gestionara |
| `version` | oui | Version du module, `MAJEUR.MINEUR.CORRECTIF` |
| `author` | oui | Auteur ou éditeur |
| `description` | oui | Une phrase, affichée dans l'écran « Modules » |
| `gestionara` | oui | Version minimale de Gestionara, `MAJEUR.MINEUR.CORRECTIF` |
| `dependencies` | non | Noms des modules nécessaires ; ils doivent être installés et activés avant |
| `permissions` | non | Permissions propres au module (voir 8) |

Changez `version` à chaque livraison : `migrate` l'enregistre et l'écran « Modules » l'affiche.

## 5. Configuration, modèles et migrations

`apps.py` déclare le module auprès de Django en héritant de `ModuleConfig` :

```python
from gestionara_sdk import ModuleConfig


class ExempleConfig(ModuleConfig):
    name = "modules.exemple"
```

`ModuleConfig` lit le manifeste, donne au module son nom comme label Django (les tables s'appellent donc `exemple_annonce`) et charge `blocks.py` et `tasks.py`.

Les modèles s'écrivent comme dans toute application Django. Pour générer une migration, le module doit être installé :

```bash
GESTIONARA_MODULES=exemple python manage.py makemigrations exemple
```

Règles :

- **Migrations réversibles** : la désinstallation joue les migrations à l'envers (`migrate exemple zero`). Une `RunPython` a toujours sa fonction inverse (au besoin `migrations.RunPython.noop`).
- **Pas de modification des tables de Gestionara** : un module ne les modifie jamais par migration. Les modèles de Gestionara (pages, médias) ne font pas partie du SDK : un module qui les lit peut cesser de fonctionner à la version suivante.
- **Liens vers les utilisateurs** : `ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)`, pour qu'un utilisateur supprimé ne supprime pas les données du module.

## 6. L'API du module

`urls.py` définit `urlpatterns`, monté automatiquement sous `/api/gestionara/modules/<nom>/` :

```python
from django.urls import path

from . import views

# API, montée sous /api/gestionara/modules/exemple/
urlpatterns = [
    path("resume/", views.resume, name="resume"),
    path("annonces/", views.annonces, name="annonces"),
    path("annonces/<int:annonce_id>/", views.annonce_detail, name="annonce-detail"),
]
```

Chaque vue est protégée par `module_permission` :

```python
from rest_framework.decorators import api_view, permission_classes
from gestionara_sdk import module_permission


@api_view(["GET", "POST"])
@permission_classes([module_permission("exemple", "gerer_annonces")])
def annonces(request):
    ...
```

`module_permission(module, codename=None)` vérifie, dans l'ordre :

1. que le module est activé ;
2. que l'utilisateur est un utilisateur de Gestionara (administrateur ou membre du groupe Employee) ;
3. si `codename` est donné, que son rôle a cette permission. Les administrateurs ont toutes les permissions des modules.

Sans `codename` (`module_permission("exemple")`), tout utilisateur de Gestionara accède à la vue : c'est le cas du résumé affiché sur le tableau de bord.

Quand le module est désactivé, toutes ses adresses répondent 404, même sans `module_permission` : la vérification se fait aussi avant la vue. Les URL nommées s'inversent avec l'espace de noms du module : `reverse("exemple:annonces")`.

Les vues suivent les règles de Gestionara : sérialiseurs DRF pour valider les données, messages d'erreur en français et sans jargon (ils s'affichent tels quels), aucun lien accepté sans `is_safe_url` (`gestionara_sdk.security`).

### Facturer depuis un module

Un module crée des factures brouillons avec `create_draft_invoice` (`gestionara_sdk.invoicing`), en indiquant `source_module` et `source_ref` pour les retrouver. Un utilisateur les relit puis les émet depuis Gestionara : un module n'émet jamais une facture lui-même. Détails : `docs/facturation.md`, section 7.

## 7. Les pages publiques

`urls.py` peut aussi définir `site_urlpatterns`, monté sous `/<nom>/` et `/en/<nom>/` :

```python
# Pages publiques, montées sous /exemple/ (et /en/exemple/)
site_urlpatterns = [
    path("", views.liste_publique, name="liste"),
]
```

Les gabarits étendent celui du site pour en garder l'en-tête, le pied de page, le style et le choix de langue :

```django
{% extends "base.html" %}
{% load i18n %}

{% block title %}{% translate "Annonces" %} - {{ site_style.site_name }}{% endblock %}

{% block maincontent %}
    <h1 class="apparition">{% translate "Annonces" %}</h1>
    ...
{% endblock %}
```

Une page du CMS ne peut pas prendre l'adresse d'un module installé : `/exemple/` est réservé. L'URL nommée d'une page publique est `exemple-site:liste`.

## 8. Permissions et rôles

Chaque permission du manifeste devient une permission Django `<module>.<codename>` :

- **À l'installation**, elle est donnée aux rôles de `default_groups` : `Employee` (employés), `Reviewer` (relecteurs), `Publisher` (publieurs).
- **Ensuite**, l'administrateur choisit les rôles dans l'écran « Modules ». Une mise à jour du module ne touche plus à ce choix.
- **Les administrateurs** (staff) ont toujours toutes les permissions des modules.
- **Une permission retirée du manifeste** est supprimée au prochain `migrate`.

Dans le code serveur :

```python
from gestionara_sdk import has_module_permission

if has_module_permission(request.user, "exemple", "gerer_annonces"):
    ...
```

Dans Gestionara, `useModulePermission('exemple', 'gerer_annonces')` renvoie `true` ou `false`, et le champ `permission` d'une entrée de menu, d'une page ou d'une carte la masque à qui n'a pas la permission. Masquer un écran ne protège rien : c'est `module_permission` qui protège les données.

## 9. Les blocs de l'éditeur de pages

Un bloc de module a pour type `<module>.<nom>` (par exemple `exemple.annonces`) et range ses réglages dans `data`. Il se déclare deux fois : côté serveur pour vérifier et afficher, côté front pour l'aperçu et les réglages.

### Côté serveur : blocks.py

```python
from gestionara_sdk import BlockError, ModuleBlock
from .models import Annonce


def clean_annonces(data):
    # Données envoyées par l'éditeur : on ne garde que ce qu'on connaît
    style = data.get("style", "info")
    if style not in ("info", "alerte"):
        raise BlockError("Le style d'une annonce est « info » ou « alerte ».")
    nombre = data.get("nombre", 3)
    if not isinstance(nombre, int) or isinstance(nombre, bool) or not 1 <= nombre <= 10:
        raise BlockError("Affichez entre 1 et 10 annonces.")
    return {"style": style, "nombre": nombre}


def display_annonces(data):
    annonces = list(Annonce.en_cours()[:data["nombre"]])
    if not annonces:
        return None
    return {**data, "annonces": annonces}


BLOCKS = [
    ModuleBlock(
        name="annonces",
        label="Annonces en cours",
        template="exemple/bloc_annonces.html",
        clean=clean_annonces,
        display=display_annonces,
        in_columns=True,
    ),
]
```

| Champ de `ModuleBlock` | Rôle |
| --- | --- |
| `name` | Nom du bloc dans le module |
| `label` | Nom affiché |
| `template` | Gabarit qui affiche le bloc sur le site |
| `clean(data)` | Appelé à chaque enregistrement de la page : renvoie des données propres ou lève `BlockError` (message affiché tel quel) |
| `display(data)` | Facultatif, appelé à chaque affichage : prépare les données du gabarit, ou renvoie `None` pour ne rien afficher |
| `in_columns` | `True` si le bloc peut être rangé dans une colonne (`False` par défaut) |

Le gabarit reçoit `block`, et `block.data` contient ce que `display` a renvoyé :

```django
<ul class="exemple-annonces exemple-annonces-{{ block.data.style }}">
    {% for annonce in block.data.annonces %}
        <li>{{ annonce.texte }}</li>
    {% endfor %}
</ul>
```

`clean` doit tout vérifier : les données viennent du navigateur. Ne renvoyez que les champs attendus, avec leurs types, et n'utilisez jamais `|safe` sur ce qu'un utilisateur a saisi.

Quand le module est désactivé ou retiré, ses blocs restent dans les pages, sans vérification (20 000 caractères au plus), et ne s'affichent pas sur le site. Ils réapparaissent si le module revient.

### Côté front : defineBlock

```tsx
import { Megaphone } from 'lucide-react';
import { defineBlock } from '@gestionara/sdk';
import { AnnoncesBlockOptions, AnnoncesBlockView } from './AnnoncesBlockView';
import type { AnnoncesBlockData } from './types';

export const annoncesBlock = defineBlock<AnnoncesBlockData>({
    name: 'annonces',
    label: 'Annonces en cours',
    icon: Megaphone,
    inColumns: true,
    create: () => ({ style: 'info', nombre: 3 }),
    View: AnnoncesBlockView,
    Options: AnnoncesBlockOptions,
});
```

- `View` est l'aperçu dans l'éditeur, dans le style du site.
- `Options` (facultatif) s'affiche dans la barre d'outils du bloc sélectionné.
- Les deux reçoivent `{ data, onChange }`. `create` donne les données d'un bloc tout juste ajouté et doit passer `clean`.
- `name` et `inColumns` doivent être les mêmes que côté serveur.

## 10. La partie front dans Gestionara

`front/index.tsx` exporte la définition du module :

```tsx
import '../static/exemple/site.css';
import './gestionara.css';
import { Megaphone } from 'lucide-react';
import { defineModule } from '@gestionara/sdk';
import AnnoncesPage from './AnnoncesPage';
import AnnoncesCard from './AnnoncesCard';
import { annoncesBlock } from './blocks';

export default defineModule({
    name: 'exemple',
    menu: [
        { path: '', label: 'Annonces', icon: Megaphone, permission: 'gerer_annonces' },
    ],
    pages: [
        { path: '', element: <AnnoncesPage />, permission: 'gerer_annonces' },
    ],
    blocks: [annoncesBlock],
    dashboardCards: [
        { id: 'annonces', title: 'Annonces', Card: AnnoncesCard },
    ],
    translations: {
        en: { 'Annonces': 'Announcements' },
    },
});
```

| Point d'accroche | Effet |
| --- | --- |
| `menu` | Entrées du menu de Gestionara. `path` est relatif à `/gestionara/modules/<nom>/` |
| `pages` | Routes React Router sous `/gestionara/modules/<nom>/` : `''` pour la première page, `'chambres/:id'`... |
| `blocks` | Blocs ajoutés à la palette de l'éditeur de pages |
| `dashboardCards` | Cartes ajoutées à l'accueil de Gestionara : Gestionara affiche le cadre et le titre, `Card` le contenu |
| `translations` | Traductions des textes du module (voir 12) |

### Ce que le module peut importer

Un module n'importe que ces paquets, partagés avec Gestionara :

- `@gestionara/sdk`
- `react`
- `react-router-dom`
- `lucide-react`

Il n'importe jamais un fichier interne de Gestionara (`gestionara/src/...`) : seul le SDK est stable d'une version à l'autre. Une autre dépendance npm se discute avant d'être ajoutée à `gestionara/package.json`.

### Le SDK : @gestionara/sdk

| Export | Usage |
| --- | --- |
| `defineModule(module)` | Définition du module, exportée par défaut depuis `front/index.tsx` |
| `defineBlock<Data>(block)` | Bloc de l'éditeur, typé avec ses propres données |
| `moduleApi(nom)` | `get`, `post`, `patch`, `delete` sur `/api/gestionara/modules/<nom>/...`, jeton CSRF compris |
| `apiFetch(url, options)` | Appel à une autre adresse de l'API ; lève une `Error` au message lisible |
| `useTranslation()` | `{ t, language, locale }` : textes traduits, dates au bon format |
| `useModulePermission(nom, codename)` | `true` si l'utilisateur connecté a la permission |
| Types | `GestionaraModule`, `ModuleBlockDefinition`, `ModuleBlockProps`, `ModuleMenuItem`, `ModulePage`, `ModuleDashboardCard` |

```tsx
import { moduleApi, useTranslation } from '@gestionara/sdk';

const api = moduleApi('exemple');

export default function AnnoncesPage() {
    const { t } = useTranslation();
    const [annonces, setAnnonces] = useState<Annonce[]>([]);

    useEffect(() => {
        api.get<Annonce[]>('annonces/').then(setAnnonces);
    }, []);
    ...
}
```

### Styles

- **Écrans de Gestionara** : `front/gestionara.css`, importé par `index.tsx`. Les classes de Gestionara sont disponibles : `page`, `gestionara-form`, `gestionara-form-row`, `gestionara-form-label`, `gestionara-form-textinput`, `btn-prim`, `btn-dan`, `page-error`.
- **Site public** : `static/<nom>/site.css` est chargé sur toutes les pages du site quand le module est activé. `index.tsx` l'importe aussi, pour que l'aperçu des blocs dans l'éditeur soit identique au site.
- **Style du site** : `site.css` utilise les variables réglées dans « Style du site » : `--site-ink` (couleur principale), `--site-on-ink` (texte sur la couleur principale), `--site-text` (texte), `--site-background` (fond), `--site-font`, `--site-heading-font`, `--site-radius`. Les anciens noms `--voxeling-*` fonctionnent encore, mais ne s'utilisent plus dans un nouveau module.
- **Préfixe** : toutes les classes d'un module commencent par son nom (`exemple-annonces`), pour ne jamais toucher au reste du site.

Pour le lint du code des modules : `pnpm lint:modules`, depuis `gestionara/`. Les règles sont celles de Gestionara ; un fichier `.tsx` n'exporte que des composants, et les définitions de blocs vont dans un fichier `.ts`.

### Compiler la partie front à part

```bash
cd gestionara && pnpm build:module exemple
```

La commande écrit `modules/exemple/static/exemple/front/index.js` (et `index.css`). Pour distribuer le module, livrez son dossier avec ces fichiers et **sans** `front/` : si les sources sont présentes, Gestionara ignore la version compilée.

- React, React Router et le SDK viennent de Gestionara et ne sont pas copiés dans le module. Les icônes utilisées de `lucide-react` le sont.
- L'adresse du fichier contient la `version` du manifeste : sans nouvelle version, les navigateurs gardent l'ancien écran.
- Si le fichier ne se charge pas, l'écran « Modules » le signale ; Gestionara et les autres modules continuent de fonctionner.

## 11. Les tâches planifiées

`tasks.py` déclare des tâches lancées à intervalle régulier :

```python
from datetime import timedelta

from django.utils import timezone
from gestionara_sdk import ModuleTask
from .models import Annonce


def desactiver_annonces_passees():
    Annonce.objects.filter(active=True, fin__lt=timezone.localdate()).update(active=False)


TASKS = [
    ModuleTask(name="desactiver_annonces_passees", run=desactiver_annonces_passees, every=timedelta(hours=1)),
]
```

Une seule ligne de cron lance les tâches de tous les modules activés dont l'heure est venue :

```text
*/5 * * * * cd /chemin/du/projet && venv/bin/python manage.py modules run-tasks
```

Règles :

- **Durée** : une tâche est courte (moins d'une minute). Un travail long se découpe en lots.
- **Idempotence** : une tâche lancée deux fois de suite ne doit rien abîmer.
- **Erreurs** : une tâche en échec n'arrête pas les autres. L'erreur est écrite dans les journaux et gardée en base (`ModuleTaskRun.last_error`) ; la tâche sera relancée à l'intervalle suivant.
- **Délai** : l'intervalle minimal effectif est celui du cron, 5 minutes.

## 12. Les traductions

Gestionara et le site existent en français et en anglais. Le français est la langue du code : chaque texte s'écrit en français, puis se traduit.

- **Écrans de Gestionara** : `t('Texte français')` avec `useTranslation()`, et la traduction dans `translations.en` de `defineModule`. Les valeurs variables s'écrivent entre accolades : `t('{count} annonce(s) en ligne', { count })`.
- **Gabarits et code serveur** : `{% translate %}` et `gettext`, comme dans le reste du site. Le module garde ses traductions dans son propre dossier `locale/` :

```bash
cd modules/hebergement
mkdir -p locale
django-admin makemessages -l en
django-admin compilemessages -l en
```

- **Contenu saisi** (textes, titres) : il n'est pas traduit automatiquement. Si le module en a besoin, il prévoit un champ `language` ou un champ par langue, comme les pages du CMS.

## 13. Les tests

Chaque module a son `tests.py`, lancé avec ceux de Gestionara quand le module est installé :

```bash
GESTIONARA_MODULES=exemple python manage.py test voxeling_main modules
```

Le module d'exemple teste les points qui comptent pour tout module, à reprendre :

- l'installation crée le module désactivé, avec ses permissions par défaut ;
- un module désactivé n'a plus d'adresses ;
- l'API refuse un utilisateur sans la permission ;
- `clean` refuse les données invalides et ne garde que les champs connus ;
- le bloc s'affiche sur le site, texte échappé ;
- les tâches ne tournent que pour un module activé, à leur intervalle ;
- la désinstallation exporte les données puis supprime les tables.

Appelez `sync_modules()` dans `setUp` pour que le module soit enregistré, et activez-le en base (`InstalledModule.objects.filter(name="exemple").update(enabled=True)`) pour tester ce qui demande un module activé.

## 14. Installer, mettre à jour, désinstaller

### Installer

1. **Copier** le dossier du module dans `modules/` (code relu au préalable).
2. **Déclarer** le module dans `.env` : `GESTIONARA_MODULES=exemple,hebergement` (noms séparés par des virgules).
3. **Compiler** Gestionara : `cd gestionara && pnpm build`. Inutile si le module est livré déjà compilé.
4. **Migrer** : `python manage.py migrate` crée les tables, enregistre le module et ses permissions ; en production, `python manage.py collectstatic` copie ses fichiers statiques.
5. **Redémarrer** le serveur (gunicorn).
6. **Activer** : un administrateur active le module dans Gestionara, écran « Modules », et choisit les rôles.

`python manage.py modules list` affiche les modules installés, leur version et leur état.

### Mettre à jour

1. **Remplacer** le code du module et changer `version` dans le manifeste.
2. **Compiler** Gestionara (sauf module livré déjà compilé), lancer `migrate` et `collectstatic`, puis redémarrer le serveur.

L'état activé et le choix des rôles sont conservés.

**Revenir à la version précédente** : jouer les migrations à l'envers jusqu'à celle de la version précédente (`python manage.py migrate hebergement 0003`), remettre l'ancien code, compiler, redémarrer.

### Désinstaller

Le code du module doit encore être présent et installé pour jouer ses migrations à l'envers :

```bash
python manage.py modules uninstall hebergement --export hebergement-sauvegarde.json
```

La commande :

1. exporte toutes les données du module (format `loaddata`) ;
2. joue ses migrations à l'envers : ses tables disparaissent ;
3. supprime ses permissions et son état.

Retirez ensuite le module de `GESTIONARA_MODULES`, compilez Gestionara et redémarrez. `--no-export` supprime sans sauvegarde. Ses blocs restent dans les pages, invisibles.

Pour simplement suspendre un module, désactivez-le dans Gestionara : ses données restent intactes.

## 15. Vérifications au démarrage

`manage.py check`, `runserver` et `migrate` vérifient les modules installés. Une erreur bloque le démarrage avec un message clair :

| Code | Problème |
| --- | --- |
| `gestionara.E001` | Un nom de `GESTIONARA_MODULES` ne se charge pas comme un module (apps.py absent ou sans `ModuleConfig`) |
| `gestionara.E002` | Manifeste absent, JSON invalide ou champ incorrect |
| `gestionara.E003` | Le module demande une version de Gestionara plus récente que celle installée |
| `gestionara.E004` | Une dépendance du module n'est pas installée |
| `gestionara.E005` | Deux blocs du module ont le même nom |
| `gestionara.E006` | Deux tâches du module ont le même nom |

Dans Gestionara, un module ne s'active que si ses dépendances sont activées, et ne se désactive pas tant qu'un module activé en dépend.

## 16. Avant de livrer un module

- [ ] `manifest.json` complet, `version` augmentée, `gestionara` à la version minimale réellement testée.
- [ ] Migrations réversibles : `migrate <nom> zero` puis `migrate <nom>` passent.
- [ ] Chaque vue d'API utilise `module_permission`, avec la bonne permission.
- [ ] Chaque `clean` de bloc vérifie tous les champs ; aucun `|safe` sur une saisie.
- [ ] Classes CSS préfixées par le nom du module.
- [ ] Textes en français, traduits en anglais (front et serveur).
- [ ] Tests du module verts : `GESTIONARA_MODULES=<nom> python manage.py test voxeling_main modules`.
- [ ] `pnpm build`, `pnpm lint:modules` et `pnpm build:module <nom>` sans erreur.
- [ ] Aucun import de `voxeling_main` hors des tests : seulement `gestionara_sdk`.
- [ ] Données personnelles : durée de conservation prévue et notée dans le registre des traitements (RGPD).

## 17. Limites actuelles

- **Installation** : un module déjà compilé ne demande plus de `pnpm build`, mais il se copie encore à la main et demande un redémarrage. Les paquets signés et leurs commandes d'installation viendront avec le magasin (v1.0).
- **Confiance** : un module installé est du code Django complet. Il n'est pas isolé : sa sécurité repose sur la relecture de son code avant installation. La signature des paquets et les permissions demandées sur les données de Gestionara viendront avec le magasin.
- **Données** : la désactivation ne supprime rien ; seule la désinstallation supprime les données, après export.

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `python manage.py modules list` | Modules installés, version, état |
| `python manage.py modules sync` | Enregistre modules et permissions (fait aussi par `migrate`) |
| `python manage.py modules run-tasks` | Lance les tâches dues (cron toutes les 5 minutes) |
| `python manage.py modules uninstall <nom> --export <fichier>` | Exporte les données puis désinstalle |
| `GESTIONARA_MODULES=<nom> python manage.py makemigrations <nom>` | Migrations du module |
| `GESTIONARA_MODULES=<nom> python manage.py test voxeling_main modules` | Tests de Gestionara et des modules |
| `pnpm build` (dans `gestionara/`) | Compile Gestionara avec la partie front des modules livrés avec leurs sources |
| `pnpm build:module <nom>` (dans `gestionara/`) | Compile la partie front d'un module, à part |
| `pnpm lint:modules` (dans `gestionara/`) | Lint du code front des modules |

## Glossaire

| Terme | Définition |
| --- | --- |
| Activé | État d'un module installé qu'un administrateur a mis en service dans l'écran « Modules ». Un module désactivé garde ses données mais n'a plus d'adresses ni d'écrans. |
| Administrateur | Utilisateur « staff » de Gestionara. Il active les modules, choisit les rôles et a toutes les permissions des modules. |
| API | Adresses `/api/gestionara/...` que les écrans de Gestionara appellent pour lire et enregistrer les données. Celles d'un module sont sous `/api/gestionara/modules/<nom>/`. |
| Application Django | Ensemble de modèles, vues, gabarits et migrations que Django charge comme un tout. La partie serveur d'un module en est une. |
| Back-office | Partie privée d'un site, où l'on gère son contenu. Ici, Gestionara. |
| Bloc | Élément d'une page dans l'éditeur (titre, image, galerie...). Un bloc de module a pour type `<module>.<nom>`. |
| Build | Compilation de Gestionara et de la partie front des modules en fichiers servis en production (`pnpm build`). |
| CMS | Gestion de contenu : pages, médias et menus du site, modifiés depuis Gestionara. |
| Cron | Planificateur du serveur qui lance une commande à heures fixes ; ici `modules run-tasks` toutes les 5 minutes. |
| CSRF | Attaque qui fait envoyer une requête par le navigateur d'un utilisateur connecté à son insu. `moduleApi` ajoute le jeton qui l'empêche. |
| Dépendance | Autre module qu'un module demande, déclaré dans `dependencies` : il doit être installé et activé avant lui. |
| DRF | Django REST Framework, la bibliothèque qui sert l'API (vues `@api_view`, sérialiseurs, permissions). |
| Échappement | Transformation des caractères spéciaux d'un texte pour qu'il s'affiche tel quel au lieu d'être lu comme du HTML. Les gabarits Django échappent par défaut. |
| Front | Partie d'un module qui s'exécute dans le navigateur, dans Gestionara : écrans, aperçu des blocs, cartes. |
| Gabarit | Fichier HTML de Django (template) qui produit une page ou un bloc du site public. |
| Gestionara | Le back-office des sites Voxeling : pages, médias, style, utilisateurs, statistiques et modules. |
| Idempotent | Se dit d'une tâche qui donne le même résultat lancée une ou plusieurs fois de suite. |
| Installé | État d'un module déclaré dans `GESTIONARA_MODULES` et migré : ses tables et permissions existent. |
| Lint | Vérification automatique du code (ESLint) qui repère les erreurs et les écarts aux règles du projet. |
| Manifeste | Fichier `manifest.json` qui décrit un module : nom, version, auteur, dépendances, permissions. |
| Migration | Fichier Django qui crée ou modifie les tables de la base, et sait revenir en arrière. |
| Module | Extension de Gestionara rangée dans `modules/<nom>/`, avec une partie serveur et, au besoin, une partie front. |
| Permission | Droit précis déclaré par un module (`<module>.<codename>`), donné à un ou plusieurs rôles. |
| Rôle | Groupe d'utilisateurs de Gestionara : employé (Employee), relecteur (Reviewer) ou publieur (Publisher). |
| SDK | Kit fourni aux modules (`@gestionara/sdk`) : fonctions et types stables pour parler à Gestionara. |
| Sérialiseur | Classe DRF qui vérifie les données reçues par l'API et met en forme celles qu'elle renvoie. |
| Tâche planifiée | Fonction d'un module lancée à intervalle régulier, déclarée dans `tasks.py`. |
| Version | Numéro `MAJEUR.MINEUR.CORRECTIF` : on augmente le majeur pour un changement incompatible, le mineur pour un ajout, le correctif pour une correction. |
