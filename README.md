# Gestionara — site et back-office

Gestionara, édité par Voxeling : un site public (Django) et son back-office (React + Vite servi par Django). Chaque client a sa propre installation ; le site d'Entreprise Voxeling en est une parmi d'autres. Son nom, son identité légale, son logo et sa page d'accueil se règlent dans Gestionara.

| Partie | Dossier | Technologies |
| --- | --- | --- |
| Site public + API | `voxeling_main/`, `voxeling_website/` | Django 6.1, Django REST Framework, PostgreSQL |
| SDK des modules | `gestionara_sdk/` (serveur), `gestionara/src/sdk.ts` (interface) | Python, TypeScript |
| Back-office Gestionara | `gestionara/` | React 19, TypeScript, Vite 8, pnpm |

## Installation en développement

Prérequis : Python 3.12, PostgreSQL, Node.js et pnpm.

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # puis remplir les valeurs, avec DEBUG_STATE=true
python manage.py migrate
python manage.py createsuperuser
```

```bash
cd gestionara
pnpm install
```

## Lancer en développement

Deux terminaux :

```bash
source venv/bin/activate
python manage.py runserver
```

```bash
cd gestionara
pnpm dev
```

- Site : http://localhost:8000/
- Gestionara : http://localhost:8000/gestionara/ (le JavaScript est servi par Vite sur le port 5173, avec rechargement à chaud)

## Tests

```bash
python manage.py test voxeling_main
```

L'utilisateur PostgreSQL doit avoir le droit de créer une base (`ALTER USER <utilisateur> CREATEDB;`), car Django crée une base de test temporaire.

## Déploiement

Installation d'un nouveau site, mise à jour, plusieurs sites sur un même serveur et sauvegardes : [`docs/installation.md`](docs/installation.md) (PDF : `python3 docs/build_pdf.py docs/installation.md`). Les changements de chaque version, et ce qu'il faut faire avant de mettre à jour : [`CHANGELOG.md`](CHANGELOG.md).

En résumé :

```bash
python3 deploy/new_site.py --domain exemple.fr                # .env avec ses clés, configurations systemd, nginx et cron
python manage.py gestionara install --site-name "Exemple"     # base, rôles, administrateur, fichiers statiques
python manage.py gestionara doctor                            # vérification
deploy/update.sh                                              # mise à jour
```

En production, `DEBUG_STATE=false` : Django lit le build de Gestionara (`gestionara/dist/`) au lieu du serveur Vite, et nginx doit transmettre `X-Forwarded-Proto` et `X-Real-IP` (modèle : `deploy/templates/nginx.conf`). Sans `X-Forwarded-Proto`, les liens envoyés par e-mail sont en `http://` et la connexion au back-office échoue (cookies `Secure`).

## Rôles du CMS

| Groupe Django | Droits dans Gestionara |
| --- | --- |
| `Employee` | Crée et modifie les pages, gère la médiathèque |
| `Reviewer` | Renvoie en brouillon une page en relecture (circuit de validation activé) |
| `Publisher` | Publie, programme et archive les pages (circuit de validation activé) |
| Statut staff | Tout, plus les utilisateurs, les menus et les paramètres du site |

Un relecteur ou un publieur doit aussi être dans `Employee` pour accéder à Gestionara. Sans circuit de validation, tout membre de `Employee` publie directement. Les groupes `Reviewer` et `Publisher` se créent dans l'admin Django (`/admin/`).

## Statistiques du site

Gestionara mesure lui-même la fréquentation, sans cookie ni outil externe :

- une page vue est enregistrée pour chaque page HTML du site affichée à un visiteur non connecté (robots exclus) ;
- l'IP n'est jamais stockée : seule une empreinte de l'IP et du navigateur, salée avec un sel qui change chaque jour, sert à compter les visites ;
- les données brutes sont gardées 13 mois, puis remplacées par des totaux par jour.

Cette dernière étape se lance chaque nuit par cron :

```bash
0 3 * * * cd /chemin/du/projet && venv/bin/python manage.py archive_stats
```

Sans `X-Real-IP` dans la configuration nginx, tous les visiteurs ont l'IP de nginx et les visites sont sous-comptées.

## Langues du site

Le français est la langue par défaut, sans préfixe dans les adresses (`/contact/`). L'anglais a ses adresses en `/en/` ; il s'ouvre aux visiteurs dans Gestionara, « Paramètres globaux ». Les pages se traduisent depuis « Contenus » (bouton Traduire) et chaque langue a ses menus.

Les textes fixes des gabarits sont dans `locale/en/LC_MESSAGES/django.po`. Après un changement de texte (gettext requis) :

```bash
python manage.py makemessages -l en -i venv -i gestionara
python manage.py compilemessages -l en -i venv
```

Le fichier compilé `django.mo` est versionné : rien à compiler au déploiement.

## Modules

Un module ajoute une fonction à Gestionara (écrans, blocs de l'éditeur, pages publiques, tâches). Guide complet : [`docs/modules.md`](docs/modules.md) (et sa version PDF, régénérée par `python3 docs/build_pdf.py`).

Un module est un dossier `modules/<nom>/`, installé en l'ajoutant à `GESTIONARA_MODULES` dans le `.env` (noms séparés par des virgules), puis :

```bash
cd gestionara && pnpm build && cd ..
python manage.py migrate
sudo systemctl restart <service gunicorn>
```

Il s'active ensuite dans Gestionara, écran « Modules » (administrateurs). Les tâches des modules tournent avec cette ligne de cron :

```text
*/5 * * * * cd /chemin/du/projet && venv/bin/python manage.py modules run-tasks
```

Tests avec un module installé : `GESTIONARA_MODULES=exemple python manage.py test voxeling_main modules`.

## Facturation électronique

Gestionara prépare les factures et une plateforme agréée (Qonto en 0.8) les émet et les transmet. Guide complet : [`docs/facturation.md`](docs/facturation.md) (PDF : `python3 docs/build_pdf.py docs/facturation.md`).

Sur chaque site : `GESTIONARA_ENCRYPTION_KEY` (générée une fois avec `python manage.py invoicing generate-key`, à sauvegarder), `QONTO_CLIENT_ID` et `QONTO_CLIENT_SECRET` (application OAuth de Voxeling), puis ce cron :

```text
*/15 * * * * cd /chemin/du/projet && venv/bin/python manage.py invoicing sync
```

Un administrateur connecte ensuite Qonto dans Gestionara, Facturation, « Paramètres ».

## Variables d'environnement

Voir `.env.example`. Toutes sont obligatoires sauf `DEBUG_STATE` (faux par défaut), `CONTACT_EMAIL`, `GESTIONARA_MODULES`, les variables de facturation (`GESTIONARA_ENCRYPTION_KEY`, `QONTO_*`), les réglages `SMTP_PORT`, `SMTP_USE_TLS`, `SMTP_USE_SSL`, `SMTP_TIMEOUT`, et ceux qui ont une valeur par défaut :

| Variable | Par défaut |
| --- | --- |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` : en production, les domaines du site |
| `STATIC_ROOT` | `staticfiles/` dans le projet |
| `MEDIA_ROOT` | `media/` dans le projet |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` | `false`, `0` |
| `GESTIONARA_SITE` | vide : nom court du site, pour `deploy/update.sh` |
| `GESTIONARA_THEME_DIR` | vide : dossier de thème de l'installation (page de connexion…), voir `docs/installation.md` |
