# Voxeling — site et back-office Gestionara

Site vitrine d'Entreprise Voxeling (Django) et Gestionara, son back-office (React + Vite servi par Django).

| Partie | Dossier | Technologies |
| --- | --- | --- |
| Site public + API | `voxeling_main/`, `voxeling_website/` | Django 6.1, Django REST Framework, PostgreSQL |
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

## Déploiement (VPS OVH, nginx + gunicorn)

En production, `DEBUG_STATE=false` : Django lit le build de Gestionara (`gestionara/dist/`) au lieu du serveur Vite.

```bash
cd <dossier du projet>
git pull
source venv/bin/activate
pip install -r requirements.txt

cd gestionara
pnpm install --frozen-lockfile
pnpm build
cd ..

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
sudo systemctl restart <service gunicorn>
```

`collectstatic` copie le site et le build de Gestionara dans `/var/www/voxeling-static`, servi par nginx sous `/static/`.

### Configuration nginx attendue

Le site doit être servi en HTTPS, et nginx doit transmettre le protocole d'origine à Django :

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location /static/ {
    alias /var/www/voxeling-static/;
}

# Images de la médiathèque (MEDIA_ROOT=/var/www/voxeling-media dans le .env)
location /media/ {
    alias /var/www/voxeling-media/;
}

# Envoi d'images jusqu'à 5 Mo depuis Gestionara
client_max_body_size 6m;
```

Sans `X-Forwarded-Proto`, les liens envoyés par e-mail (définition du mot de passe) sont en `http://` et la connexion au back-office échoue (cookies `Secure`).

## Rôles du CMS

| Groupe Django | Droits dans Gestionara |
| --- | --- |
| `Employee` | Crée et modifie les pages, gère la médiathèque |
| `Reviewer` | Renvoie en brouillon une page en relecture (circuit de validation activé) |
| `Publisher` | Publie, programme et archive les pages (circuit de validation activé) |
| Statut staff | Tout, plus les utilisateurs, les menus et les paramètres du site |

Un relecteur ou un publieur doit aussi être dans `Employee` pour accéder à Gestionara. Sans circuit de validation, tout membre de `Employee` publie directement. Les groupes `Reviewer` et `Publisher` se créent dans l'admin Django (`/admin/`).

## Variables d'environnement

Voir `.env.example`. Toutes sont obligatoires sauf `DEBUG_STATE` (faux par défaut), `CONTACT_EMAIL` et les réglages `SMTP_PORT`, `SMTP_USE_TLS`, `SMTP_USE_SSL`, `SMTP_TIMEOUT`.
