# Cahier des charges de Gestionara

Spécification du produit · version 1.0 · Voxeling

## 1. Le document

### Identification

| Élément | Valeur |
| --- | --- |
| Produit | Gestionara, site public et back-office |
| Éditeur | Voxeling |
| Version du document | 1.0, projet à valider |
| Date | 9 décembre 2026 |
| Version du logiciel décrite | 0.9 (livrée) et 1.0 (cible) |
| Documents liés | `docs/installation.md`, `docs/facturation.md`, `docs/modules.md`, `CHANGELOG.md` |

### Objet

Ce cahier des charges est la référence de Gestionara. Il décrit ce que le produit fait, les exigences techniques, de sécurité et légales qu'il respecte, ce qui reste à faire pour la version 1.0, et comment vérifier chaque fonction. Il s'adresse à l'équipe Voxeling et à ses partenaires.

Il ne remplace pas les guides : l'installation, la facturation électronique et la création de modules y sont décrites pas à pas.

### Conventions

Chaque exigence a un numéro unique, repris par les critères de recette (section 9).

| Préfixe | Domaine |
| --- | --- |
| `CPT` | Comptes, connexion et rôles |
| `TDB` | Tableau de bord |
| `CNT` | Contenus et circuit de publication |
| `EDT` | Éditeur de pages |
| `MED` | Médiathèque et documents |
| `NAV` | Menus, en-tête et pied de page |
| `STY` | Style et identité du site |
| `LNG` | Langues |
| `STA` | Statistiques de fréquentation |
| `FAC` | Facturation électronique |
| `MOD` | Modules |
| `PUB` | Site public |
| `TEC`, `SEC`, `DON`, `ACC`, `EXP` | Exigences techniques, sécurité, données personnelles, accessibilité, exploitation |

La colonne « Version » indique la version qui livre l'exigence : **0.9** pour ce qui existe déjà, **1.0** pour ce qui reste à faire avant la version 1.0.

## 2. Présentation de Gestionara

### Le produit

Gestionara est un site internet et son back-office, édités par Voxeling. Un client y gère seul son site : pages, images, menus, apparence, langues, et suit sa fréquentation. Il peut aussi y émettre ses factures électroniques. Des modules ajoutent des fonctions propres à un métier (réservations, ventes…).

### Principes

- **Une installation par client** : son domaine, sa base de données, ses clés et son service. Plusieurs installations peuvent partager un serveur, isolées les unes des autres.
- **Aucun élément propre à un client dans le code** : nom, identité légale, logo, couleurs et page d'accueil se règlent dans Gestionara.
- **Pas de service tiers pour le fonctionnement courant** : la mesure d'audience est faite par Gestionara, sans cookie ni outil externe.
- **Le client garde la main sur les actes légaux** : une facture n'est jamais émise automatiquement.
- **Extensible sans toucher au cœur** : un module s'installe, s'active et se retire sans modifier le code de Gestionara.

### Périmètre

| Dans le périmètre | Hors périmètre |
| --- | --- |
| Site public multilingue, généré depuis le CMS | Boutique en ligne complète (paiement en ligne) |
| Back-office Gestionara | Comptabilité, déclarations fiscales |
| Facturation électronique via une plateforme agréée | Numérotation et archivage légal des factures, faits par la plateforme |
| Mesure d'audience intégrée | Outils marketing (e-mailing, publicité) |
| Contrat de module et module d'exemple | Modules métier, objets de leurs propres cahiers des charges |
| Outils d'installation et de mise à jour | Hébergement mutualisé géré par un tiers |

![Tableau de bord de Gestionara](captures/02-tableau-de-bord.png)

## 3. Utilisateurs et rôles

### Profils

| Profil | Besoin |
| --- | --- |
| Visiteur | Consulter le site, contacter l'entreprise, dans sa langue |
| Rédacteur | Créer et modifier les pages, gérer les images et documents |
| Relecteur | Relire les pages et les renvoyer en brouillon si besoin |
| Publieur | Publier, programmer et archiver les pages |
| Administrateur | Tout gérer : utilisateurs, apparence, identité, langues, modules, facturation |
| Exploitant (Voxeling) | Installer, mettre à jour, sauvegarder et surveiller les installations |

### Rôles dans Gestionara

| Rôle | Droits |
| --- | --- |
| `Employee` | Accès à Gestionara ; crée et modifie les pages, gère la médiathèque |
| `Reviewer` | Renvoie en brouillon une page en relecture (circuit de validation activé) |
| `Publisher` | Publie, programme et archive les pages (circuit de validation activé) |
| Administrateur (statut staff) | Tout, plus les utilisateurs, les menus, l'en-tête, le pied de page et les paramètres du site |
| Permission « Gérer les factures » | Crée, émet et suit les factures, sans accès aux paramètres de facturation |

Un relecteur ou un publieur doit aussi être `Employee`. Sans circuit de validation, tout `Employee` publie directement.

## 4. Exigences fonctionnelles

### 4.1 Comptes, connexion et rôles

| N° | Exigence | Version |
| --- | --- | --- |
| CPT-01 | Un administrateur crée un compte avec un nom d'utilisateur, une adresse e-mail et des rôles ; le compte n'est créé que si l'e-mail de choix du mot de passe part. | 0.9 |
| CPT-02 | Le nouvel utilisateur choisit son mot de passe depuis un lien personnel, valable une seule fois, sur une page aux couleurs de Gestionara. Un lien expiré l'indique clairement. | 0.9 |
| CPT-03 | La connexion se fait sur une page propre à Gestionara, personnalisable par installation (thème). | 0.9 |
| CPT-04 | Après 5 échecs de connexion depuis une même adresse IP sur un même compte, ou 20 échecs depuis une même adresse IP, la connexion est bloquée 15 minutes, sur toutes les pages de connexion. | 0.9 |
| CPT-05 | Un mot de passe compte au moins 8 caractères, n'est ni courant, ni entièrement numérique, ni proche des informations du compte. | 0.9 |
| CPT-06 | Chaque utilisateur modifie ses nom, prénom, adresse e-mail, mot de passe et langue de Gestionara. Changer de mot de passe ferme ses autres sessions. | 0.9 |
| CPT-07 | Un administrateur modifie les rôles d'un utilisateur, le désactive ou le supprime. | 0.9 |
| CPT-08 | « Mot de passe oublié ? » : un utilisateur demande lui-même un lien de réinitialisation depuis la page de connexion, sans révéler si le compte existe. | 1.0 |
| CPT-09 | Un administrateur renvoie le lien de choix du mot de passe à un utilisateur qui ne l'a pas utilisé. | 1.0 |
| CPT-10 | Le blocage après échecs (CPT-04) vaut pour tout le serveur, quel que soit le processus qui reçoit la requête. | 0.9 |

![Page de connexion](captures/01-connexion.png)

![Gestion des utilisateurs](captures/13-utilisateurs.png)

### 4.2 Tableau de bord

| N° | Exigence | Version |
| --- | --- | --- |
| TDB-01 | L'accueil de Gestionara affiche les visites, pages vues et messages reçus sur 7, 30 ou 90 jours, avec l'évolution par rapport à la période précédente. | 0.9 |
| TDB-02 | Il affiche la courbe de fréquentation, les pages les plus vues, les sources de trafic, les sites référents et les appareils. | 0.9 |
| TDB-03 | Il donne un raccourci vers les dernières pages modifiées. | 0.9 |
| TDB-04 | Si la facturation est utilisée, une carte résume les montants à encaisser, les retards, les refus et les erreurs. | 0.9 |
| TDB-05 | Un module actif peut ajouter ses propres cartes, visibles selon les droits de l'utilisateur. | 0.9 |

### 4.3 Contenus et circuit de publication

| N° | Exigence | Version |
| --- | --- | --- |
| CNT-01 | La liste des contenus montre toutes les pages avec leur titre, leur langue, leur adresse, leur statut, leur auteur et leur date de modification. | 0.9 |
| CNT-02 | Une page a un titre, une adresse (slug) unique dans sa langue, un contenu en blocs, un titre et une description pour les moteurs de recherche, et peut être exclue de l'indexation. | 0.9 |
| CNT-03 | Statuts : brouillon, en relecture, programmée, publiée, archivée. Seules les pages publiées, et les pages programmées une fois leur date passée, sont visibles des visiteurs. | 0.9 |
| CNT-04 | Le circuit de validation (relecture puis publication) s'active dans les paramètres globaux. Activé, seul un publieur ou un administrateur publie. | 0.9 |
| CNT-05 | Une publication se programme à une date et une heure futures. | 0.9 |
| CNT-06 | Une page se prévisualise telle que les visiteurs la verront, avant publication. | 0.9 |
| CNT-07 | Une page se traduit depuis la liste des contenus : la traduction est une page liée, avec sa propre adresse et son propre statut. Supprimer l'original garde les traductions. | 0.9 |

![Liste des contenus](captures/03-contenus.png)

### 4.4 Éditeur de pages

| N° | Exigence | Version |
| --- | --- | --- |
| EDT-01 | L'éditeur montre la page telle qu'elle sera publiée, avec l'en-tête et le pied de page du site. | 0.9 |
| EDT-02 | Blocs disponibles : titre, texte, image, galerie, bouton, formulaire de contact, colonnes, vidéo, fichier, section ; les modules actifs ajoutent les leurs. | 0.9 |
| EDT-03 | Les blocs s'ajoutent depuis une palette, se déplacent par glisser-déposer et se suppriment. | 0.9 |
| EDT-04 | Le bloc Texte accepte gras, italique, souligné, barré, listes et liens. Le serveur ne garde qu'une liste fermée de balises ; un texte collé perd sa mise en forme d'origine. | 0.9 |
| EDT-05 | Une image s'ancre à gauche, au centre ou à droite. | 0.9 |
| EDT-06 | Une galerie compte jusqu'à 30 images avec une description chacune, en grille ou en carrousel (défilement de 2 à 15 secondes, coupé pour les visiteurs qui réduisent les animations). | 0.9 |
| EDT-07 | Une section regroupe jusqu'à 30 blocs, en largeur du contenu, en pleine largeur ou bord à bord, avec couleur ou image de fond, voile sombre jusqu'à 80 %, couleur du texte automatique ou forcée et quatre espacements. | 0.9 |
| EDT-08 | Les colonnes contiennent chacune jusqu'à 20 blocs ; ni section ni formulaire de contact dans une colonne. | 0.9 |
| EDT-09 | L'aperçu se règle en ordinateur, tablette (768 px) et mobile (375 px). | 0.9 |
| EDT-10 | Un administrateur ajoute du CSS et du JavaScript propres à une page ; ils s'appliquent au site et à la prévisualisation, pas à l'éditeur. | 0.9 |
| EDT-11 | Le contenu est vérifié par le serveur à chaque enregistrement : types de blocs, champs, longueurs et adresses. Un contenu invalide est refusé avec un message précis. | 0.9 |
| EDT-12 | Un bouton reste lisible quel que soit le fond de la section qui le contient. | 1.0 |
| EDT-13 | Une section sans couleur de fond choisie l'indique comme telle dans ses réglages, sans afficher de couleur par défaut. | 1.0 |

![Éditeur de pages](captures/04-editeur.png)

![Section et ses réglages](captures/05-editeur-section.png)

![Aperçu mobile dans l'éditeur](captures/06-editeur-mobile.png)

### 4.5 Médiathèque et documents

| N° | Exigence | Version |
| --- | --- | --- |
| MED-01 | Les images (JPEG, PNG, WebP, GIF, 5 Mo au plus) s'envoient dans la médiathèque avec un texte alternatif obligatoire. | 0.9 |
| MED-02 | Les documents PDF (10 Mo au plus) s'envoient dans une bibliothèque ; le serveur vérifie qu'il s'agit d'un vrai PDF. | 0.9 |
| MED-03 | Le fichier d'un média ou d'un document ne se remplace pas ; il se supprime, et le fichier disparaît du serveur avec lui. | 0.9 |
| MED-04 | L'éditeur choisit images et documents dans la médiathèque, sans quitter la page. | 0.9 |

![Médiathèque](captures/07-mediatheque.png)

### 4.6 Menus, en-tête et pied de page

| N° | Exigence | Version |
| --- | --- | --- |
| NAV-01 | Chaque langue a son menu d'en-tête et son menu de pied de page, faits de liens vers des pages du site ou des adresses externes. | 0.9 |
| NAV-02 | Un clic sur l'en-tête ou le pied de page dans l'éditeur ouvre leurs réglages : couleur, forme, en-tête fixe, texte du pied de page, réseaux sociaux et liens du menu. | 0.9 |
| NAV-03 | En-tête et pied de page sont communs à toutes les pages ; seul un administrateur les modifie, les autres les voient en lecture seule. | 0.9 |
| NAV-04 | Le pied de page contient toujours les liens vers les mentions légales, la politique de confidentialité et le plan du site. | 0.9 |

### 4.7 Style et identité du site

| N° | Exigence | Version |
| --- | --- | --- |
| STY-01 | « Style du site » règle le nom du site, le logo, l'icône d'onglet, les couleurs, les polices des titres et du texte, et l'arrondi des angles. Sans logo, le nom du site s'affiche seul. | 0.9 |
| STY-02 | « Identité du site » règle l'entreprise (raison sociale, forme juridique, adresse, contacts, SIREN, immatriculation, code NAF, TVA), le responsable de la publication, l'hébergeur, la description du site et la page d'accueil. | 0.9 |
| STY-03 | Les mentions légales et la politique de confidentialité sont générées depuis l'identité du site. | 0.9 |
| STY-04 | La page d'accueil est une page du CMS, avec ses traductions ; sans choix, un accueil simple affiche le logo, le nom, la description et un bouton de contact. | 0.9 |

![Style du site](captures/14-style-du-site.png)

![Identité du site](captures/15-identite-du-site.png)

### 4.8 Langues

| N° | Exigence | Version |
| --- | --- | --- |
| LNG-01 | Le site est en français par défaut, sans préfixe d'adresse ; l'anglais a ses adresses en `/en/`. | 0.9 |
| LNG-02 | Un administrateur ouvre ou ferme l'anglais aux visiteurs dans les paramètres globaux. | 0.9 |
| LNG-03 | Les textes fixes du site public sont traduits. | 0.9 |
| LNG-04 | Chaque utilisateur choisit la langue de Gestionara (français ou anglais). | 0.9 |
| LNG-05 | Tous les écrans de Gestionara sont traduits en anglais. | 1.0 |

![Paramètres globaux](captures/17-parametres-globaux.png)

### 4.9 Statistiques de fréquentation

| N° | Exigence | Version |
| --- | --- | --- |
| STA-01 | Une page vue est comptée pour chaque page HTML affichée à un visiteur non connecté ; les robots et l'équipe connectée ne sont pas comptés. | 0.9 |
| STA-02 | L'adresse IP n'est jamais enregistrée : une empreinte de l'IP et du navigateur, salée avec un sel qui change chaque jour, sert à compter les visites. | 0.9 |
| STA-03 | Aucun cookie ni stockage sur l'appareil du visiteur n'est utilisé pour la mesure d'audience. | 0.9 |
| STA-04 | Les données brutes sont gardées 13 mois, puis remplacées par des totaux par jour. | 0.9 |
| STA-05 | Les messages reçus par le formulaire de contact sont comptés par jour, sans en garder le contenu. | 0.9 |

### 4.10 Facturation électronique

Gestionara prépare les factures ; une plateforme agréée par l'État (PA) les numérote, produit le document Factur-X, les transmet et renvoie leur suivi. Détails : `docs/facturation.md`.

| N° | Exigence | Version |
| --- | --- | --- |
| FAC-01 | Un administrateur connecte la plateforme (Qonto) depuis Gestionara ; les accès sont chiffrés avec une clé propre à l'installation. | 0.9 |
| FAC-02 | Les paramètres de facturation (IBAN, franchise de TVA, délai d'échéance et conditions de paiement) sont réservés aux administrateurs. | 0.9 |
| FAC-03 | Les clients facturés sont des entreprises (SIREN obligatoire pour une entreprise française) ou des particuliers. | 0.9 |
| FAC-04 | Une facture se prépare en brouillon : lignes avec intitulé, quantité, unité, prix HT et taux de TVA (20, 10, 5,5, 2,1 ou 0 % pour la franchise en base). | 0.9 |
| FAC-05 | L'émission envoie la facture à la plateforme, qui la numérote et la transmet si le client est inscrit au réseau ; une facture émise ne se modifie plus et ne se supprime jamais. | 0.9 |
| FAC-06 | Le statut d'une facture s'actualise tous les quarts d'heure ou à la demande (déposée, reçue, approuvée, refusée, encaissée…). | 0.9 |
| FAC-07 | Une facture se marque payée ; une facture non transmise s'annule ; une facture transmise se corrige par un avoir, préparé avec toutes ses lignes en négatif. | 0.9 |
| FAC-08 | Si la transmission échoue après la création chez la plateforme, elle se relance sans créer de doublon ; une seule émission a lieu à la fois. | 0.9 |
| FAC-09 | Les factures reçues des fournisseurs sont récupérées et consultables. | 0.9 |
| FAC-10 | Un module crée des factures brouillons ; seul un utilisateur les émet. | 0.9 |
| FAC-11 | Une seconde plateforme, Pennylane, est disponible au choix de Qonto. | 1.0 |

![Liste des factures](captures/08-factures.png)

![Facture](captures/09-facture.png)

![Paramètres de facturation](captures/12-parametres-facturation.png)

### 4.11 Modules

Détails : `docs/modules.md`.

| N° | Exigence | Version |
| --- | --- | --- |
| MOD-01 | Un module est un dossier `modules/<nom>/` qui déclare dans un manifeste son nom, sa version, ses permissions, ses écrans, ses blocs, ses pages publiques et ses tâches. | 0.9 |
| MOD-02 | Un module n'est chargé que s'il est listé dans le `.env` de l'installation, puis activé par un administrateur dans l'écran « Modules ». | 0.9 |
| MOD-03 | Un module ajoute des écrans à Gestionara, des blocs à l'éditeur, des pages publiques, des cartes au tableau de bord et des tâches planifiées. | 0.9 |
| MOD-04 | La désactivation d'un module ne supprime aucune donnée ; seule la désinstallation les supprime, après export. | 0.9 |
| MOD-05 | Gestionara vérifie au démarrage les modules installés (manifeste, version requise, dépendances, noms en double) et refuse de démarrer en cas d'erreur. Un module ne s'active que si ses dépendances sont actives. | 0.9 |
| MOD-06 | Un module d'exemple sert de modèle et de test au contrat de module. | 0.9 |
| MOD-07 | Magasin de modules : un module s'installe et se met à jour sans reconstruire l'interface de Gestionara. | 1.0 |
| MOD-08 | Les paquets de modules sont signés, et un module déclare les données de Gestionara auxquelles il accède. | 1.0 |

![Écran des modules](captures/16-modules.png)

### 4.12 Site public

| N° | Exigence | Version |
| --- | --- | --- |
| PUB-01 | Chaque page publiée a sa propre adresse, dans sa langue, avec son titre et sa description pour les moteurs de recherche. | 0.9 |
| PUB-02 | Le formulaire de contact envoie le message par e-mail à l'adresse de contact de l'installation, à raison de 5 messages par heure et par adresse IP au plus ; un champ piège et un délai minimal écartent les robots. | 0.9 |
| PUB-03 | Mentions légales, politique de confidentialité et plan du site sont toujours accessibles. | 0.9 |
| PUB-04 | Le site s'affiche correctement sur ordinateur, tablette et mobile. | 0.9 |
| PUB-05 | Le site publie un `sitemap.xml` des pages publiées et un `robots.txt` qui l'indique. | 1.0 |

![Site public](captures/19-site-public.png)

## 5. Exigences techniques

### Architecture

| N° | Exigence | Version |
| --- | --- | --- |
| TEC-01 | Site public et API : Django 6.1, Django REST Framework, PostgreSQL. | 0.9 |
| TEC-02 | Back-office : React 19, TypeScript, Vite, servi par Django. | 0.9 |
| TEC-03 | Production : Debian ou Ubuntu, nginx, gunicorn (service systemd), Python 3.12, HTTPS par certbot. | 0.9 |
| TEC-04 | Toute la configuration propre à une installation est lue dans son `.env` ; le code est identique pour toutes. | 0.9 |
| TEC-05 | L'API n'accepte que la session de l'utilisateur connecté, et limite chaque utilisateur à 120 requêtes par minute. | 0.9 |
| TEC-06 | Les tâches de fond (archivage des statistiques, suivi des factures, tâches des modules) tournent par cron. | 0.9 |

### Compatibilité et performances

| N° | Exigence | Version |
| --- | --- | --- |
| TEC-07 | Gestionara et le site fonctionnent sur les deux dernières versions de Chrome, Edge, Firefox et Safari, sur ordinateur et mobile. | 1.0 |
| TEC-08 | Une page publique s'affiche en moins de 2 secondes sur une connexion 4G, sur un serveur à 2 cœurs et 4 Go de mémoire. | 1.0 |
| TEC-09 | Les images envoyées sont réduites à plusieurs tailles et servies à la taille d'affichage. | 1.0 |

### Qualité

| N° | Exigence | Version |
| --- | --- | --- |
| TEC-10 | Le serveur est couvert par des tests automatiques (154 en 0.9), lancés avant chaque version. | 0.9 |
| TEC-11 | Le code du back-office passe la vérification de types et le linter sans erreur. | 0.9 |
| TEC-12 | Chaque version a ses changements et ses étapes de mise à jour dans `CHANGELOG.md`. | 0.9 |

## 6. Sécurité

| N° | Exigence | Version |
| --- | --- | --- |
| SEC-01 | En production, tout passe en HTTPS ; les cookies de session et CSRF sont réservés à HTTPS. | 0.9 |
| SEC-02 | Les requêtes ne sont acceptées que pour les domaines déclarés de l'installation. | 0.9 |
| SEC-03 | Toute action du back-office vérifie les droits de l'utilisateur côté serveur, pas seulement dans l'interface. | 0.9 |
| SEC-04 | Le texte enrichi est filtré par le serveur selon une liste fermée de balises et d'attributs. | 0.9 |
| SEC-05 | Le code personnalisé des pages (CSS et JavaScript) n'est écrit que par un administrateur et ne s'exécute pas dans l'éditeur. | 0.9 |
| SEC-06 | Les accès aux plateformes de facturation sont chiffrés ; la clé de chiffrement est propre à chaque installation et sauvegardée à part de la base. | 0.9 |
| SEC-07 | Chaque installation a son utilisateur système, son rôle PostgreSQL et son service durci ; le `.env` n'est lisible que par elle. | 0.9 |
| SEC-08 | Les secrets ne sont jamais dans le dépôt : seul `.env.example` est distribué. | 0.9 |
| SEC-09 | L'administration Django (`/admin/`) est retirée ou réservée aux adresses de Voxeling en production. | 1.0 |
| SEC-10 | Le site envoie une politique de sécurité du contenu (CSP) et les en-têtes de sécurité recommandés. | 1.0 |

## 7. Données personnelles et obligations légales

### Données personnelles (RGPD)

| N° | Exigence | Version |
| --- | --- | --- |
| DON-01 | Le client de Voxeling est responsable du traitement des données de son site ; Voxeling, qui l'héberge, est sous-traitant. Un accord de traitement des données accompagne chaque contrat d'hébergement. | 1.0 |
| DON-02 | La mesure d'audience ne garde ni adresse IP ni identifiant durable du visiteur (STA-02, STA-03). | 0.9 |
| DON-03 | Les messages du formulaire de contact ne sont pas conservés dans Gestionara : ils sont envoyés par e-mail. | 0.9 |
| DON-04 | La politique de confidentialité est générée et tenue à jour depuis l'identité du site. | 0.9 |
| DON-05 | Un administrateur exporte et supprime les données d'un utilisateur de Gestionara. | 1.0 |

### Autres obligations

- **Mentions légales** (loi pour la confiance dans l'économie numérique, art. 6) : entreprise éditrice, responsable de la publication et hébergeur, générés depuis l'identité du site.
- **Facturation électronique** : réception obligatoire pour toutes les entreprises à partir du 1er septembre 2026 ; émission obligatoire pour les grandes entreprises et les ETI à cette date, puis pour les PME et microentreprises au 1er septembre 2027. Gestionara passe par une plateforme agréée, seule habilitée à transmettre.
- **Conservation des factures** : 10 ans (art. L123-22 du Code de commerce). Une facture émise ne se supprime pas dans Gestionara ; l'archivage légal est fait par la plateforme.

### Accessibilité

| N° | Exigence | Version |
| --- | --- | --- |
| ACC-01 | Toute image du site a un texte alternatif, obligatoire à l'envoi. | 0.9 |
| ACC-02 | Les animations s'arrêtent pour les visiteurs qui ont demandé à les réduire. | 0.9 |
| ACC-03 | Les formulaires associent chaque champ à son libellé et annoncent leurs erreurs. | 0.9 |
| ACC-04 | Le site public atteint le niveau AA du référentiel RGAA, vérifié par un audit. | 1.0 |
| ACC-05 | Gestionara s'utilise entièrement au clavier. | 1.0 |

## 8. Exploitation, maintenance et support

### Installation et mise à jour

| N° | Exigence | Version |
| --- | --- | --- |
| EXP-01 | Un nouveau site s'installe avec `deploy/new_site.py` (`.env` avec ses clés, configurations systemd, nginx et cron) puis `manage.py gestionara install`. | 0.9 |
| EXP-02 | `manage.py gestionara doctor` vérifie la configuration d'une installation, et l'envoi des e-mails avec `--smtp`. | 0.9 |
| EXP-03 | `deploy/update.sh` met un site à jour en une commande : code, dépendances, interface, migrations, fichiers statiques, redémarrage et vérification. | 0.9 |
| EXP-04 | Les migrations de données reprennent automatiquement l'existant d'une version à l'autre. | 0.9 |

### Versions

- **Numérotation** : `majeure.mineure.correctif`. Un correctif ne demande aucune action ; une version mineure peut demander des réglages, listés dans `CHANGELOG.md`, « À faire avant la mise à jour ».
- **Suivi** : chaque installation hébergée par Voxeling reçoit les correctifs de sécurité dans la semaine de leur publication, et les versions mineures après recette sur un site de test.
- **Dépendances** : Django, Django REST Framework et les bibliothèques du back-office sont suivies ; une faille publiée sur l'une d'elles déclenche un correctif.

### Sauvegardes

| N° | Exigence | Version |
| --- | --- | --- |
| EXP-05 | La base et la médiathèque de chaque site sont sauvegardées chaque nuit. | 0.9 |
| EXP-06 | Le `.env`, qui contient la clé de chiffrement, est sauvegardé à part de la base. | 0.9 |
| EXP-07 | Les sauvegardes sont copiées hors du serveur, gardées 30 jours, et une restauration est testée chaque trimestre. | 1.0 |
| EXP-08 | Les sauvegardes se lancent par un script fourni, avec rotation automatique. | 1.0 |

### Conservation des données

| Donnée | Durée |
| --- | --- |
| Visites brutes | 13 mois, puis totaux par jour |
| Totaux de fréquentation | Durée de vie du site |
| Factures émises | 10 ans au moins, chez la plateforme ; jamais supprimées dans Gestionara |
| Pages, médias et documents | Jusqu'à leur suppression par le client |
| Comptes utilisateurs | Jusqu'à leur suppression par un administrateur |
| Sauvegardes | 30 jours (EXP-07) |

### Réversibilité

Le client peut quitter Voxeling en gardant ses données :

- la base PostgreSQL complète et la médiathèque lui sont remises dans des formats standard (sauvegarde PostgreSQL, archive des fichiers) ;
- le contenu des pages est stocké en JSON, documenté et lisible sans Gestionara ;
- les factures restent chez la plateforme, dans le compte du client ;
- les accès à la plateforme sont révoqués par le client depuis son compte.

| N° | Exigence | Version |
| --- | --- | --- |
| EXP-09 | Un administrateur exporte depuis Gestionara les pages, les médias et les clients facturés dans une archive. | 1.0 |

### Support

- **Canal** : par e-mail à Voxeling, les jours ouvrés.
- **Prise en compte** : un site inaccessible est traité en priorité, le jour même ; une anomalie bloquante sous 2 jours ouvrés ; une demande d'évolution est étudiée et planifiée dans une version.
- **Documentation** : guides d'installation, de facturation et de création de modules ; manuel d'utilisation en 1.0.

Les engagements chiffrés du support et de l'hébergement sont fixés dans le contrat de chaque client.

## 9. Critères de recette

Une version est acceptée quand les tests automatiques passent, que la vérification de l'installation ne signale aucune erreur, et que les scénarios ci-dessous donnent le résultat attendu sur une installation de test.

### Vérifications automatiques

| Vérification | Commande | Résultat attendu |
| --- | --- | --- |
| Tests du serveur | `python manage.py test voxeling_main modules` | Tous réussis |
| Types du back-office | `npx tsc -b` | Aucune erreur |
| Linter | `pnpm lint` et `pnpm lint:modules` | Aucune erreur |
| Construction | `pnpm build` | Construction réussie |
| Installation | `python manage.py gestionara doctor --smtp` | Aucune erreur |

### Comptes et connexion

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-CPT-01 | Un administrateur crée un compte. | L'utilisateur reçoit un e-mail avec un lien ; le compte apparaît dans la liste. |
| R-CPT-02 | Le serveur d'e-mail est arrêté, un administrateur crée un compte. | Un message d'erreur s'affiche ; le compte n'est pas créé. |
| R-CPT-03 | L'utilisateur ouvre le lien et choisit un mot de passe conforme. | Il arrive sur la page de connexion de Gestionara et peut se connecter. |
| R-CPT-04 | Il rouvre le même lien. | La page « Lien expiré » s'affiche. |
| R-CPT-05 | Il choisit « 12345678 ». | Le mot de passe est refusé avec la règle non respectée. |
| R-CPT-06 | Six mots de passe faux de suite, sur `/gestionara/login/` ou `/admin/login/`. | La sixième tentative est refusée pour 15 minutes sur les deux pages, même avec le bon mot de passe ; le titulaire se connecte depuis une autre adresse IP. |
| R-CPT-07 | Un `Employee` ouvre l'écran des utilisateurs par son adresse. | L'accès est refusé. |
| R-CPT-08 | Un utilisateur change de mot de passe. | Ses autres sessions sont fermées. |

### Contenus et éditeur

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-CNT-01 | Créer une page, ajouter un bloc de chaque type, enregistrer, recharger. | Tous les blocs sont retrouvés à l'identique. |
| R-CNT-02 | Prévisualiser puis publier la page. | La prévisualisation et la page publiée sont identiques. |
| R-CNT-03 | Ouvrir la page brouillon en visiteur. | Page introuvable (404). |
| R-CNT-04 | Programmer la page pour dans 5 minutes. | Invisible avant l'heure, visible après, sans action. |
| R-CNT-05 | Circuit activé : un rédacteur tente de publier. | La publication est refusée ; il peut passer la page en relecture. |
| R-CNT-06 | Traduire la page en anglais et la publier. | Elle s'affiche sous `/en/<adresse>/`, avec le menu anglais. |
| R-CNT-07 | Coller un texte mis en forme depuis un traitement de texte. | Seules les mises en forme autorisées restent. |
| R-CNT-08 | Section bord à bord avec un carrousel. | Le carrousel occupe toute la largeur de l'écran et défile à l'intervalle choisi. |
| R-CNT-09 | Aperçu mobile, puis ouverture de la page sur un téléphone. | Les deux affichages concordent. |
| R-NAV-01 | Un administrateur change la couleur de l'en-tête et ajoute un lien au pied de page depuis l'éditeur. | Les changements apparaissent sur toutes les pages du site. |
| R-NAV-02 | Un `Employee` clique sur l'en-tête. | Les réglages sont en lecture seule. |

### Médias

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-MED-01 | Envoyer une image de 6 Mo. | Refusée : « L'image dépasse 5 Mo. » |
| R-MED-02 | Envoyer une image sans texte alternatif. | Refusée. |
| R-MED-03 | Envoyer un fichier texte renommé en `.pdf`. | Refusé : seuls les PDF sont acceptés. |
| R-MED-04 | Supprimer un média. | Il disparaît de la médiathèque et du serveur. |

### Style, identité et langues

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-STY-01 | Changer couleurs, polices et logo. | Le site, l'éditeur et la page de connexion les reprennent. |
| R-STY-02 | Remplir l'éditeur et l'hébergeur dans « Identité du site ». | Les mentions légales les affichent. |
| R-STY-03 | Choisir une page du CMS comme accueil. | Elle s'affiche à la racine du site, et sa traduction sous `/en/`. |
| R-LNG-01 | Fermer l'anglais aux visiteurs. | Les adresses `/en/` renvoient « page introuvable ». |

### Statistiques

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-STA-01 | Visiter trois pages en navigation privée. | Une visite et trois pages vues apparaissent sur le tableau de bord. |
| R-STA-02 | Visiter le site connecté à Gestionara. | Rien n'est compté. |
| R-STA-03 | Inspecter les cookies du site en visiteur. | Aucun cookie de mesure d'audience. |
| R-STA-04 | Lancer `archive_stats` sur des données de plus de 13 mois. | Les visites brutes sont supprimées, les totaux par jour restent. |

### Site public

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-PUB-01 | Envoyer six messages de contact en une heure depuis la même adresse. | Les cinq premiers partent ; le sixième est refusé avec un message. |
| R-PUB-02 | Envoyer le formulaire de contact moins de 3 secondes après l'avoir affiché. | L'envoi est refusé ; il passe en le renvoyant. |
| R-PUB-03 | Mettre un retour à la ligne dans le nom, ou arrêter le serveur d'e-mail. | Pas d'erreur 500 : le message part sur une ligne, ou un message d'erreur s'affiche. |

### Facturation

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-FAC-01 | Connecter Qonto depuis les paramètres. | La connexion est indiquée active ; elle tient au-delà d'une heure. |
| R-FAC-02 | Créer une entreprise française sans SIREN. | Refusé. |
| R-FAC-03 | Émettre une facture à une entreprise partenaire inscrite au réseau. | Elle reçoit un numéro, part sur le réseau, son statut évolue. |
| R-FAC-04 | Tenter de modifier ou supprimer une facture émise. | Impossible. |
| R-FAC-05 | Faire un avoir sur cette facture. | Un brouillon d'avoir est créé avec les lignes en négatif. |
| R-FAC-06 | Un utilisateur sans la permission « Gérer les factures » ouvre la facturation. | L'accès est refusé. |
| R-FAC-07 | Cliquer deux fois de suite sur « Émettre », ou émettre depuis deux sessions à la fois. | Une seule facture est créée chez la plateforme. |

### Modules

| N° | Scénario | Résultat attendu |
| --- | --- | --- |
| R-MOD-01 | Installer le module d'exemple et l'activer. | Son écran, son bloc et sa page publique apparaissent. |
| R-MOD-02 | Le désactiver. | Ses écrans et blocs disparaissent ; ses données restent. |
| R-MOD-03 | Installer un module au manifeste invalide. | Gestionara refuse de démarrer et nomme l'erreur. |

## 10. Feuille de route vers la 1.0

### Fonctions

| Lot | Contenu | Exigences |
| --- | --- | --- |
| Comptes | Mot de passe oublié, renvoi du lien | CPT-08, CPT-09 |
| Facturation | Connecteur Pennylane (réponse de Pennylane attendue vers le 10 décembre 2026) | FAC-11 |
| Modules | Magasin de modules, paquets signés, permissions déclarées | MOD-07, MOD-08 |
| Référencement | `sitemap.xml` et `robots.txt` | PUB-05 |
| Langues | Traduction complète de Gestionara en anglais | LNG-05 |
| Données | Export depuis Gestionara, export et suppression des données d'un utilisateur | EXP-09, DON-05 |
| Performances | Images à plusieurs tailles, objectif de temps d'affichage | TEC-08, TEC-09 |

### Sécurité, accessibilité et exploitation

| Lot | Contenu | Exigences |
| --- | --- | --- |
| Sécurité | Administration Django fermée ou restreinte, en-têtes de sécurité et CSP | SEC-09, SEC-10 |
| Accessibilité | Audit RGAA du site public, navigation au clavier dans Gestionara | ACC-04, ACC-05 |
| Compatibilité | Recette sur les navigateurs cibles | TEC-07 |
| Sauvegardes | Script fourni, copie hors serveur, test de restauration | EXP-07, EXP-08 |
| Légal | Accord de traitement des données pour les contrats d'hébergement | DON-01 |

### Corrections connues

- Un bouton placé dans une section de la couleur principale devient invisible (EDT-12).
- La pastille « Fond » d'une section affiche du bleu quand aucune couleur n'est choisie (EDT-13).
- Le séparateur du pied de page de la page de connexion s'affiche comme un petit trait vertical.
- Le guide des modules cite encore les anciens commentaires en français du module d'exemple.

### Documentation

- Manuel d'utilisation de la 1.0, illustré par les captures de `docs/captures/`.
- Mise à jour des guides d'installation, de facturation et de modules pour la 1.0.

### Évolutions après la 1.0

Elles dépendent des plateformes de facturation, qui ne les documentent pas encore :

- transmission électronique des avoirs ;
- e-reporting des ventes aux particuliers et à l'étranger ;
- exonérations de TVA autres que la franchise en base (export, autoliquidation) ;
- suivi des factures par notifications instantanées (webhooks) au lieu d'une interrogation toutes les 15 minutes ;
- relais central de connexion aux plateformes, au-delà d'une dizaine de sites hébergés.

## Glossaire

| Terme | Définition |
| --- | --- |
| Avoir | Facture négative qui annule tout ou partie d'une facture émise |
| Bloc | Élément de contenu d'une page : titre, texte, image, section… |
| CMS | Système de gestion de contenu : la partie de Gestionara qui gère les pages |
| CSP | Politique de sécurité du contenu : liste des sources qu'un navigateur accepte de charger |
| Factur-X | Format de facture électronique, à la fois PDF lisible et données structurées |
| Installation | Un site Gestionara avec son domaine, sa base, son `.env` et son service |
| Manifeste | Fichier qui décrit un module et ce qu'il ajoute à Gestionara |
| Module | Extension de Gestionara : écrans, blocs, pages publiques, tâches |
| PA | Plateforme agréée par l'État pour émettre et recevoir les factures électroniques |
| RGAA | Référentiel général d'amélioration de l'accessibilité |
| RGPD | Règlement général sur la protection des données |
| Slug | Partie de l'adresse propre à une page, par exemple `chambres` dans `/chambres/` |
