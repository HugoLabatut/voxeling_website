# Déploiement actuel de Gestionara

Ce document décrit le déploiement de la version actuelle du projet sur un VPS Debian ou Ubuntu, ainsi que la procédure de mise à jour. Le guide détaillé de création de sites et de configuration du serveur est dans [`installation.md`](installation.md).

## Architecture en production

- **Django** sert le site public et l'API.
- **React, TypeScript et Vite** construisent le back-office Gestionara. En production, Django sert le build présent dans `gestionara/dist/` ; le serveur Vite de développement n'est pas utilisé.
- **PostgreSQL** stocke les données.
- **Gunicorn**, géré par `systemd`, exécute Django. La configuration standard utilise un socket Unix.
- **nginx** termine HTTPS, sert les fichiers statiques et les médias, puis transmet les requêtes à Gunicorn.
- **Certbot** fournit le certificat HTTPS.
- **Cron** lance les tâches d'archivage des statistiques, de synchronisation de facturation et, si nécessaire, des modules.

Chaque installation a son propre fichier `.env`, sa base et son service systemd. Le `.env` contient des secrets : il ne doit ni être commité ni être partagé.

## Installation standard d'un nouveau site

Les étapes complètes sont détaillées dans [`installation.md`](installation.md). Le flux général est le suivant :

1. Installer les paquets système requis sur le VPS : Python 3.12 et `venv`, PostgreSQL, nginx, Git, Certbot, gettext, Node.js 22+ et pnpm.
2. Créer un utilisateur Unix dédié et cloner le dépôt sur le VPS.
3. Créer **sur le VPS** un environnement virtuel. Ne jamais copier le `venv/` d'un Mac ou d'un autre serveur : ses exécutables contiennent des chemins propres à la machine.
4. Installer les dépendances Python et construire l'interface Gestionara.
5. Générer les fichiers de configuration propres au site :

   ```bash
   python3 deploy/new_site.py --domain exemple.fr
   ```

   Cette commande crée `.env` et les modèles de service systemd, nginx et cron sous `deploy/build/<site>/`. Elle ne remplace jamais un `.env` existant.
6. Compléter les identifiants SMTP et, si la facturation est utilisée, les identifiants Qonto dans `.env`.
7. Créer le rôle et la base PostgreSQL, puis les dossiers de médias et de fichiers statiques.
8. Construire Gestionara, installer le site et créer l'administrateur :

   ```bash
   cd gestionara
   pnpm install --frozen-lockfile
   pnpm build
   cd ..
   venv/bin/python manage.py gestionara install --site-name "Nom du site"
   ```
9. Installer et activer les fichiers systemd, nginx et cron générés. Vérifier nginx, obtenir le certificat HTTPS avec Certbot, puis lancer :

   ```bash
   venv/bin/python manage.py gestionara doctor --smtp
   ```

Le DNS du domaine doit pointer vers le VPS avant la demande de certificat. En production, `DEBUG_STATE=false` et `ALLOWED_HOSTS` doit contenir les domaines servis. nginx doit transmettre `X-Forwarded-Proto` et `X-Real-IP`.

## Mise à jour standard

Avant chaque mise à jour, lire dans [`CHANGELOG.md`](../CHANGELOG.md) la version cible et toutes les rubriques « À faire avant la mise à jour » des versions sautées. Les réglages nginx ou les variables `.env` peuvent devoir être adaptés.

Avant toute mise à jour :

1. **Vérifier que la version à déployer est sur la branche suivie par le serveur.** `deploy/update.sh` fait un `git pull` de la branche installée, en général `main` : le travail doit y être commité, poussé et fusionné.

   ```bash
   git branch --show-current
   git log --oneline -1
   ```

2. **Sauvegarder la base et la médiathèque.** Une migration ne s'annule pas toujours ; sans sauvegarde, une mise à jour ratée peut perdre des données.

   ```bash
   sudo -u postgres pg_dump --format=custom <base> > /sauvegardes/<site>/base-avant-maj-$(date +%F).dump
   sudo tar -czf /sauvegardes/<site>/media-avant-maj-$(date +%F).tar.gz -C <dossier parent de MEDIA_ROOT> <dossier media>
   ```

Puis, depuis le dossier du projet, en tant qu'utilisateur Unix du site :

```bash
sudo -u <site> deploy/update.sh
```

Le script `deploy/update.sh` effectue successivement :

1. `git pull --ff-only` ;
2. installation des dépendances Python dans `venv/` ;
3. installation des dépendances front-end et build Vite ;
4. migrations PostgreSQL ;
5. collecte des fichiers statiques ;
6. tentative de redémarrage du service ;
7. vérification avec `gestionara doctor`.

Pour redémarrer sans interaction, l'utilisateur du site doit avoir l'autorisation sudo limitée au redémarrage de son service. Sinon, le script affiche une commande à exécuter par un administrateur. Vérifier le résultat final : un `doctor` réussi ne prouve pas à lui seul que le bon service a été redémarré.

Après déploiement, vérifier le service, nginx et les journaux :

```bash
sudo systemctl status gestionara-<site> --no-pager
sudo journalctl -u gestionara-<site> -n 100 --no-pager
sudo nginx -t
```

Consulter le journal Gunicorn si le service ne démarre pas. Si nginx a été modifié, ne le recharger qu'après validation de sa configuration :

```bash
sudo nginx -t && sudo systemctl reload nginx
```

## Premier déploiement de la 0.9

Cette section s'ajoute à la mise à jour standard pour tout site installé avant la 0.9, dont le site Voxeling. Les étapes viennent de [`CHANGELOG.md`](../CHANGELOG.md), de la section 8 d'[`installation.md`](installation.md) et de l'audit de sécurité du 9 décembre 2026.

### Avant la mise à jour

1. **Sauvegarder** la base et la médiathèque (voir « Mise à jour standard »). La 0.9 applique les migrations 0010 à 0012 : reprise de l'identité du site, code personnalisé des pages, table de cache partagée.
2. **Compléter le `.env`** du site :
   - `ALLOWED_HOSTS=entreprise-voxeling.com,www.entreprise-voxeling.com,<IP du serveur>` : sans cette ligne, Django refuse toutes les requêtes ;
   - `STATIC_ROOT=/var/www/voxeling-static` : sans cette ligne, les fichiers statiques changent de dossier ;
   - `GESTIONARA_SITE=<nom>` si le service s'appelle `gestionara-<nom>` ;
   - `DEBUG_STATE=false` : la branche `main` antérieure à la 0.9 active DEBUG quand cette variable manque ;
   - une nouvelle `DJANGO_SECRET_KEY` : une ancienne clé figure dans l'historique du dépôt, qui est public. Les utilisateurs devront se reconnecter.

   Pour générer une clé :

   ```bash
   venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

   Le `.env` se modifie directement sur le serveur ; ses valeurs ne se copient ni dans un ticket, ni dans une messagerie.
3. **Mettre à jour la configuration nginx** du site à partir de `deploy/templates/nginx.conf` :
   - la ligne `limit_req_zone` et le bloc `location ~ ^/(gestionara/login|admin/login|contact|en/contact)/$`, qui limitent chaque adresse IP à 20 requêtes par minute sur les pages de connexion et de contact ;
   - le bloc `location /admin/`, décommenté avec les adresses IP de Voxeling, pour réserver l'administration Django.

   Puis valider et recharger :

   ```bash
   sudo nginx -t && sudo systemctl reload nginx
   ```

### Après la mise à jour

1. Vérifier qu'une adresse inexistante du site affiche une page 404 simple, sans détails techniques : DEBUG est bien désactivé.
2. Vérifier que `/admin/` est refusé depuis une adresse IP non autorisée.
3. Se connecter à Gestionara, puis recréer l'ancienne page d'accueil dans « Contenus », la publier et la choisir dans « Identité du site ». En attendant, l'accueil simple s'affiche.
4. Créer un utilisateur d'essai : le lien reçu par e-mail doit ouvrir la page « Choisir un mot de passe » de Gestionara, et non plus l'ancienne page. Supprimer ensuite cet utilisateur.
5. Envoyer un message depuis le formulaire de contact et vérifier sa réception.

## Installation Voxeling historique

Le site Voxeling a été installé avant les outils de déploiement standard. Son projet serait sous `~/www/voxeling_website` et son service systemd nommé `voxeling` : ces noms sont à vérifier sur le serveur. La procédure standard génère `/srv/<site>/app` et un service `gestionara-<site>`.

Avant d'utiliser le script de mise à jour standard, vérifier les noms réellement installés :

```bash
systemctl list-units --type=service --all | grep -E 'voxeling|gestionara'
```

Si le service est toujours nommé `voxeling`, `deploy/update.sh` ne le redémarrera pas automatiquement : il recherche `GESTIONARA_SITE` puis construit le nom `gestionara-<valeur>`. Pour cette installation historique, la mise à jour peut être effectuée manuellement depuis son dossier, après la sauvegarde et les étapes de « Premier déploiement de la 0.9 » :

```bash
cd ~/www/voxeling_website
git pull --ff-only
venv/bin/pip install -r requirements.txt
cd gestionara
pnpm install --frozen-lockfile
pnpm build
cd ..
venv/bin/python manage.py migrate --noinput
venv/bin/python manage.py collectstatic --noinput
venv/bin/python manage.py gestionara doctor
sudo systemctl restart voxeling
sudo systemctl status voxeling --no-pager
```

Le chemin et le nom du service ci-dessus restent à confirmer : vérifier les unités systemd et le dossier de déploiement avant d'exécuter les commandes. `migrate` crée aussi la table de cache de la 0.9 : aucune commande supplémentaire n'est nécessaire.

## Incidents fréquents

### `externally-managed-environment` ou Django introuvable

Le `pip` appelé est probablement celui du système (`/usr/bin/pip3`) et non celui du virtualenv. Activer le virtualenv, puis vérifier les chemins :

```bash
source venv/bin/activate
which python
which pip
```

Ou utiliser directement ses exécutables :

```bash
venv/bin/pip install -r requirements.txt
venv/bin/python manage.py check
```

Si `venv/bin/pip` référence un ancien chemin local (par exemple un chemin macOS), supprimer et recréer le virtualenv **sur le VPS**, avec la version de Python supportée, puis réinstaller les dépendances. Ne pas utiliser `--break-system-packages`.

### Le service ne redémarre pas

Vérifier le nom exact du service, les permissions et les journaux :

```bash
sudo systemctl status <service> --no-pager
sudo journalctl -u <service> -n 100 --no-pager
```

### « Bad Request (400) » sur toutes les pages

Le domaine utilisé n'est pas dans `ALLOWED_HOSTS`. Ajouter au `.env` tous les domaines servis (avec et sans `www`), puis redémarrer le service.

### « Trop de tentatives de connexion »

Après 5 échecs depuis une même adresse IP sur un même compte, ou 20 depuis une même adresse IP, la connexion est bloquée 15 minutes. Attendre, ou se connecter depuis une autre adresse. Pour débloquer tout de suite, vider le cache :

```bash
venv/bin/python manage.py shell -c "from django.core.cache import cache; cache.clear()"
```

### Pages statiques ou fichiers médias absents

Vérifier les valeurs `STATIC_ROOT` et `MEDIA_ROOT` dans `.env`, l'alias nginx correspondant, les permissions des dossiers, puis relancer :

```bash
venv/bin/python manage.py collectstatic --noinput
```
