# Installer et mettre à jour Gestionara

Guide d'exploitation · Gestionara 0.9 · Voxeling

Chaque client a sa propre installation de Gestionara : son domaine, sa base de données, son `.env` et son service. Plusieurs installations peuvent partager un même serveur. Ce guide décrit un VPS Debian ou Ubuntu avec nginx, PostgreSQL et gunicorn.

## 1. Organisation sur le serveur

Pour un site au nom court `gite-des-pins` :

| Élément | Emplacement |
| --- | --- |
| Utilisateur Unix | `gite-des-pins` (un par site) |
| Projet | `/srv/gite-des-pins/app` |
| Configuration et clés | `/srv/gite-des-pins/app/.env` (droits 600) |
| Base PostgreSQL et son rôle | `gite_des_pins` |
| Fichiers statiques | `/var/www/gite-des-pins/static` |
| Médiathèque | `/var/www/gite-des-pins/media` |
| Service | `gestionara-gite-des-pins` (gunicorn, socket dans `/run/gestionara-gite-des-pins/`) |
| nginx | `/etc/nginx/sites-available/gestionara-gite-des-pins` |

Le nom court se tire du domaine (`gite-des-pins.fr` donne `gite-des-pins`) ; il ne change plus ensuite.

## 2. Préparer le serveur (une seule fois)

```bash
sudo apt install python3.12 python3.12-venv postgresql nginx certbot python3-certbot-nginx git gettext
```

Node.js et pnpm servent à construire l'interface de Gestionara : Node.js 22 ou plus, puis `sudo npm install -g pnpm`.

## 3. Nouveau site

Les commandes suivantes utilisent `gite-des-pins` et `gite-des-pins.fr` : remplacez-les.

### Code et clés

```bash
sudo adduser --system --group --home /srv/gite-des-pins gite-des-pins
sudo -u gite-des-pins git clone <adresse du dépôt> /srv/gite-des-pins/app
cd /srv/gite-des-pins/app
sudo -u gite-des-pins python3.12 -m venv venv
sudo -u gite-des-pins venv/bin/pip install -r requirements.txt
sudo -u gite-des-pins python3 deploy/new_site.py --domain gite-des-pins.fr
```

`new_site.py` crée le `.env` (droits 600) avec une clé Django, un mot de passe de base de données et une clé de chiffrement générés pour ce site. Il écrit aussi la configuration systemd, nginx et cron dans `deploy/build/gite-des-pins/`. Il n'écrase jamais un `.env` existant.

Complétez ensuite le `.env` : `SMTP_*`, `EMAIL_HOST_USER`, `CONTACT_EMAIL`, et `QONTO_CLIENT_ID` / `QONTO_CLIENT_SECRET` pour la facturation.

### Base de données et dossiers

```bash
sudo -u postgres createuser gite_des_pins
sudo -u postgres psql -c "ALTER ROLE gite_des_pins PASSWORD '$(sudo grep ^DB_PASSWORD= .env | cut -d= -f2-)'"
sudo -u postgres createdb --owner gite_des_pins gite_des_pins
sudo mkdir -p /var/www/gite-des-pins/static /var/www/gite-des-pins/media
sudo chown -R gite-des-pins:www-data /var/www/gite-des-pins
```

Le mot de passe passe du `.env` à PostgreSQL sans s'afficher.

### Interface et installation

```bash
cd gestionara && sudo -u gite-des-pins pnpm install --frozen-lockfile && sudo -u gite-des-pins pnpm build && cd ..
sudo -u gite-des-pins venv/bin/python manage.py gestionara install --site-name "Gîte des Pins"
```

`gestionara install` applique les migrations, crée les rôles (`Employee`, `Reviewer`, `Publisher`), enregistre le nom du site, demande l'administrateur, copie les fichiers statiques, puis vérifie l'installation. Elle peut être relancée sans risque.

### Service, nginx et HTTPS

```bash
sudo cp deploy/build/gite-des-pins/gunicorn.service /etc/systemd/system/gestionara-gite-des-pins.service
sudo systemctl enable --now gestionara-gite-des-pins
sudo cp deploy/build/gite-des-pins/nginx.conf /etc/nginx/sites-available/gestionara-gite-des-pins
sudo ln -s /etc/nginx/sites-available/gestionara-gite-des-pins /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d gite-des-pins.fr -d www.gite-des-pins.fr
sudo crontab -u gite-des-pins deploy/build/gite-des-pins/crontab
```

Le DNS du domaine doit déjà pointer vers le serveur pour que `certbot` obtienne le certificat. Le cron est décalé de quelques minutes par rapport aux autres sites.

### Dernières étapes

1. **Qonto** : ajouter `https://gite-des-pins.fr/api/gestionara/invoicing/qonto/callback/` aux adresses de retour de l'application Voxeling sur developers.qonto.com.
2. **Gestionara** : se connecter sur `https://gite-des-pins.fr/gestionara/`, remplir « Identité du site » (mentions légales, description, page d'accueil) et « Style du site » (logo, icône, couleurs).
3. **Vérification** : `sudo -u gite-des-pins venv/bin/python manage.py gestionara doctor --smtp`. Aucune ligne ne doit commencer par ✗.

### Limites de débit et administration Django

La configuration nginx générée limite chaque adresse IP à 20 requêtes par minute sur les pages de connexion et de contact. Gestionara bloque en plus une connexion après 5 échecs (par adresse IP et nom d'utilisateur) ou 20 échecs (par adresse IP), sur toutes les pages de connexion.

L'administration Django (`/admin/`) sert à gérer les groupes et permissions. Pour la réserver à vos adresses IP, décommentez le bloc `location /admin/` de la configuration nginx du site et indiquez-les, puis `sudo nginx -t && sudo systemctl reload nginx`.

## 4. Mettre à jour

Lisez d'abord `CHANGELOG.md` : la section « À faire avant la mise à jour » d'une version liste les réglages à ajouter au `.env`.

```bash
cd /srv/gite-des-pins/app
sudo -u gite-des-pins deploy/update.sh
```

`update.sh` récupère le code, installe les dépendances, reconstruit l'interface, applique les migrations, copie les fichiers statiques, redémarre le service puis lance `gestionara doctor`. Pour que le redémarrage se fasse sans mot de passe, ajoutez avec `sudo visudo -f /etc/sudoers.d/gestionara` :

```text
gite-des-pins ALL=(root) NOPASSWD: /usr/bin/systemctl restart gestionara-gite-des-pins
```

Sinon, `update.sh` affiche la commande de redémarrage à lancer.

## 5. Plusieurs sites sur un même serveur

Chaque site est isolé des autres :

- **Un utilisateur Unix par site** : le `.env` (droits 600) et les fichiers d'un site ne sont pas lisibles par les autres. Une faille dans un site ne donne pas accès aux clés des autres.
- **Un rôle PostgreSQL par site**, propriétaire de sa seule base.
- **Un service durci** : `NoNewPrivileges`, `ProtectSystem`, écriture limitée au dossier du site et à sa médiathèque.
- **Une clé de chiffrement par site** : une sauvegarde de base qui fuit ne donne pas accès au compte Qonto du client sans la clé.
- **Des tâches planifiées décalées** : les sites n'interrogent pas Qonto à la même minute.

Limite : un accès root au serveur donne accès à tous les `.env`. Dans ce cas, révoquez le secret de l'application Qonto sur developers.qonto.com, générez-en un nouveau, mettez-le dans chaque `.env`, et faites reconnecter Qonto aux clients.

## 6. Sauvegardes

Pour chaque site, chaque nuit :

```bash
sudo -u postgres pg_dump --format=custom gite_des_pins > /sauvegardes/gite-des-pins/base-$(date +%F).dump
sudo tar -czf /sauvegardes/gite-des-pins/media-$(date +%F).tar.gz -C /var/www/gite-des-pins media
```

Le `.env` se sauvegarde **à part**, par exemple dans un gestionnaire de mots de passe : une archive qui contient à la fois la base et la clé de chiffrement annule l'intérêt du chiffrement. Sans le `.env`, une base restaurée fonctionne, mais Qonto doit être reconnecté.

## 7. Personnaliser la page de connexion

La connexion à Gestionara (`/gestionara/login/`) et le choix du mot de passe ont leur propre mise en page, indépendante du site public. Par défaut, elles reprennent le logo, le nom, les couleurs et les polices de « Style du site ».

| Fichier | Rôle |
| --- | --- |
| `voxeling_main/templates/gestionara/auth_base.html` | Mise en page commune : blocs `brand`, `content`, `footer`, `extra_head`, `extra_scripts` |
| `voxeling_main/templates/gestionara/login.html` | Formulaire de connexion : blocs `heading` et `intro` |
| `voxeling_main/templates/gestionara/set_password.html` | Choix du mot de passe, depuis le lien reçu par e-mail |
| `voxeling_main/static/gestionara/auth.css` | Style ; les variables `--auth-*` en tête du fichier suffisent pour un premier design |

Pour changer le design de **toutes** les installations, modifiez ces fichiers dans le dépôt.

Pour changer le design d'**une seule** installation, sans toucher au code : créez un dossier de thème et indiquez-le dans le `.env`.

```text
/srv/gite-des-pins/theme/
    templates/gestionara/login.html     (facultatif)
    static/gestionara/auth.css          (facultatif)
    static/gestionara/fond.jpg          (vos images)
```

```bash
GESTIONARA_THEME_DIR=/srv/gite-des-pins/theme
```

Un fichier du thème remplace celui du projet qui a le même chemin ; les autres restent ceux du projet. Un `login.html` de thème peut ne changer qu'un bloc : `{% extends "gestionara/auth_base.html" %}` puis le bloc voulu. Le formulaire garde les champs `username`, `password` et `next`, et `{% csrf_token %}`. Après une modification du dossier `static/`, lancez `collectstatic` (fait par `deploy/update.sh`). `gestionara doctor` vérifie que le dossier existe.

## 8. Passer un site existant en 0.9

Pour le site Voxeling, installé avant la 0.9 :

1. Ajouter au `.env` : `ALLOWED_HOSTS=entreprise-voxeling.com,www.entreprise-voxeling.com,<IP du serveur>` et `STATIC_ROOT=/var/www/voxeling-static`. Sans eux, Django refuse les requêtes et les fichiers statiques changent de dossier.
2. Ajouter `GESTIONARA_SITE=<nom du service sans gestionara->` si le service s'appelle `gestionara-<nom>` ; sinon redémarrer le service à la main.
3. Mettre à jour (section 4). La migration reprend automatiquement l'identité de Voxeling (mentions légales), son logo et son icône.
4. Recréer l'ancienne page d'accueil dans « Contenus » (titre, texte, image, bouton), la publier, puis la choisir dans « Identité du site ». En attendant, l'accueil simple s'affiche : logo, nom, description et bouton de contact.

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `python3 deploy/new_site.py --domain <domaine>` | `.env` avec ses clés, et configurations systemd, nginx et cron |
| `python manage.py gestionara install` | Base, rôles, nom du site, administrateur, fichiers statiques |
| `python manage.py gestionara doctor` | Vérifie la configuration ; `--smtp` teste aussi les e-mails |
| `deploy/update.sh` | Mise à jour complète d'un site |
| `python manage.py invoicing generate-key` | Nouvelle clé de chiffrement (site sans connexion Qonto) |

## Glossaire

| Terme | Définition |
| --- | --- |
| `.env` | Fichier de configuration d'un site : domaines, base de données, e-mails, clés. Jamais commité, jamais partagé. |
| certbot | Outil qui obtient et renouvelle gratuitement le certificat HTTPS (Let's Encrypt). |
| Cron | Planificateur de tâches de Linux : suivi des factures, tâches des modules, statistiques. |
| gunicorn | Serveur qui exécute Django ; nginx lui transmet les requêtes. |
| HSTS | En-tête qui impose HTTPS au navigateur pendant une durée donnée. |
| Migration | Mise à jour de la structure de la base, appliquée par `migrate`. |
| nginx | Serveur web : HTTPS, fichiers statiques et médiathèque, transmission à gunicorn. |
| systemd | Gestionnaire des services de Linux : démarre gunicorn et le relance en cas d'arrêt. |
