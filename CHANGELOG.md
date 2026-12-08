# Changelog

Versions de Gestionara. Avant une mise à jour, lire « À faire avant la mise à jour » de chaque version entre l'ancienne et la nouvelle (voir `docs/installation.md`).

## 0.9.0 — Distribution

Gestionara s'installe chez d'autres clients : une installation par site, sans rien de propre à Voxeling dans le code.

- **Identité du site** : nouvel écran de Gestionara (administrateurs). Éditeur, hébergeur, description et page d'accueil. Les mentions légales et la politique de confidentialité en sont générées.
- **Page d'accueil** au choix parmi les pages du CMS, avec ses traductions ; sinon un accueil simple.
- **Style du site** : icône de l'onglet (favicon) ; sans logo, le nom du site seul.
- **Site neutre** : plus de « Entreprise Voxeling », de nom ou d'adresse en dur dans les gabarits ; nom et pied de page par défaut vides.
- **Réglages par `.env`** : `ALLOWED_HOSTS`, `STATIC_ROOT`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `GESTIONARA_SITE`.
- **Installation** : `deploy/new_site.py` (`.env` avec ses clés, configurations systemd, nginx et cron), `manage.py gestionara install` et `manage.py gestionara doctor`, `deploy/update.sh`.
- **gunicorn** ajouté à `requirements.txt`.
- **Documentation** : `docs/installation.md`.

### Éditeur de contenu

- **Texte enrichi** : gras, italique, souligné, barré, listes et liens dans le bloc Texte. Le serveur ne garde qu'une liste fermée de balises ; un texte collé perd sa mise en forme d'origine. Les textes existants passent en texte enrichi à leur première modification.
- **Ancrage des images** à gauche, au centre ou à droite (une image pleine largeur passe à 50 %).
- **Galerie** : une description sous chaque image, et un affichage en carrousel (défilement automatique de 2 à 15 secondes, coupé pour les visiteurs qui réduisent les animations).
- **Code personnalisé** : CSS et JavaScript propres à une page, écrits par un administrateur seulement, dans la barre latérale de l'éditeur. Ils s'appliquent au site et à la prévisualisation, pas à l'éditeur.
- **Aperçu tablette (768 px) et mobile (375 px)** dans l'éditeur.

### À faire avant la mise à jour

- Ajouter au `.env` les domaines du site : `ALLOWED_HOSTS=exemple.fr,www.exemple.fr`. Sans eux, seuls `localhost` et `127.0.0.1` sont acceptés.
- Ajouter au `.env` le dossier actuel des fichiers statiques : `STATIC_ROOT=/var/www/...` (auparavant `/var/www/voxeling-static`, écrit dans le code).
- Site Voxeling : son identité, son logo et son icône sont repris par la migration ; recréer l'ancienne page d'accueil dans le CMS puis la choisir dans « Identité du site ».

## 0.8.0 — Facturation électronique

Factures, avoirs, clients et factures reçues, émis par une plateforme agréée (Qonto). Voir `docs/facturation.md`.

## 0.7.0 — Modules

Contrat de module, module d'exemple et guide de création. Voir `docs/modules.md`.

## 0.6.0 — Tableau de bord, personnalisation, style et langues

## 0.3.0 — Socle, CMS et édition visuelle

## 0.0.0 — Utilisateurs
