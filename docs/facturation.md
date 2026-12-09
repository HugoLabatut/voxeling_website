# Facturation électronique

Guide d'installation et d'utilisation · Gestionara 0.8 · Voxeling

Gestionara prépare les factures ; une plateforme agréée (PA) par l'État les numérote, produit le document conforme (Factur-X), les transmet au client sur le réseau de facturation électronique et renvoie leur suivi. Gestionara récupère aussi les factures reçues des fournisseurs.

La version 0.8 se connecte à **Qonto**. Le contrat de connecteur permet d'ajouter d'autres plateformes (voir 8).

## 1. Ce que fait Gestionara

| Fonction | Où |
| --- | --- |
| Clients facturés (entreprises et particuliers) | Facturation, onglet « Clients » |
| Factures et avoirs : brouillon, émission, suivi | Facturation, onglet « Factures » |
| Factures reçues des fournisseurs | Facturation, onglet « Factures reçues » |
| Plateforme, IBAN, TVA, conditions | Facturation, onglet « Paramètres » (administrateurs) |
| À encaisser, retards, refus, erreurs | Carte « Facturation » de l'accueil |

Ce que fait la plateforme, et non Gestionara : la numérotation, le document Factur-X, la transmission, l'archivage légal côté plateforme et l'annuaire des entreprises.

## 2. Mise en place pour Voxeling (une seule fois)

Voxeling enregistre **une** application OAuth sur [developers.qonto.com](https://developers.qonto.com/), valable pour tous les sites clients. Qonto la vérifie en un jour environ.

- **Adresses de retour** (redirect URI) : une par site, `https://<domaine du site>/api/gestionara/invoicing/qonto/callback/`, et `http://localhost:8000/api/gestionara/invoicing/qonto/callback/` pour le développement.
- **Droits** (scopes) : `offline_access`, `client.read`, `client.write`, `client_invoice.write`, `client_invoices.read`, `supplier_invoice.read`, `attachment.read`.
- **Licence DSP2** : répondre « No ». Gestionara ne lit pas les comptes bancaires et ne lance aucun paiement.

`offline_access` est indispensable : sans lui, la connexion expire au bout d'une heure.

`organization.read` n'est volontairement pas demandé : il ouvre l'accès aux comptes bancaires, ce qui demande une licence DSP2 ou une revue réglementaire de Qonto. L'IBAN est donc saisi à la main dans les paramètres.

### Sites hébergés par Voxeling

Tous les sites que Voxeling installe et héberge partagent cette application :

- **Nouveau site** : ajouter son adresse de retour dans les réglages de l'application sur developers.qonto.com, avant la première connexion. Sinon, Qonto refuse la connexion.
- **Identifiants** : le même `QONTO_CLIENT_ID` et le même `QONTO_CLIENT_SECRET` dans le `.env` de chaque site, uniquement sur des serveurs gérés par Voxeling.
- **Clé de chiffrement** : une `GESTIONARA_ENCRYPTION_KEY` différente par site. Une fuite sur un site n'expose ainsi que les accès Qonto de ce site.

### Gestionara installé par un tiers

Si Gestionara est installé par quelqu'un d'autre (code vendu, partagé ou publié) :

- **Le secret de Voxeling ne se donne jamais.** Avec lui, n'importe qui pourrait se présenter sous le nom « Gestionara » sur l'écran d'autorisation de Qonto, au nom de Voxeling.
- **Le tiers crée sa propre application** sur developers.qonto.com, comme décrit plus haut, et met ses identifiants dans son `.env`. Le code ne change pas : tout est lu dans `.env`.
- **Seul `.env.example` est distribué**, jamais un `.env` réel.

Au-delà d'une dizaine de sites hébergés, ajouter une adresse de retour par site devient lourd. Une évolution possible : un relais central sur entreprise-voxeling.com, seul à détenir le secret, par lequel passeraient toutes les connexions.

## 3. Mise en place sur un site

Dans le `.env` du site :

```bash
# Clé de chiffrement des accès aux plateformes : à générer une fois, à sauvegarder, à ne jamais changer
GESTIONARA_ENCRYPTION_KEY=
# Application OAuth de Voxeling sur developers.qonto.com
QONTO_CLIENT_ID=
QONTO_CLIENT_SECRET=
```

La clé se génère avec :

```bash
python manage.py invoicing generate-key
```

Puis ajouter la tâche de suivi au cron, toutes les 15 minutes :

```text
*/15 * * * * cd /chemin/du/projet && venv/bin/python manage.py invoicing sync
```

Elle actualise le statut des factures émises depuis moins d'un an et récupère les factures reçues.

**La clé de chiffrement** protège les jetons d'accès Qonto enregistrés en base : sans elle, une copie de la base ne permet pas d'agir sur le compte Qonto du client. Si elle est perdue ou changée, il suffit de reconnecter Qonto ; aucune facture n'est perdue.

## 4. Connexion du client à Qonto

Le client doit avoir un compte Qonto (offre gratuite « Qonto PA » possible), avec la facturation électronique activée et son SIREN inscrit à l'annuaire.

1. Un administrateur ouvre Facturation, onglet « Paramètres », et clique sur « Connecter Qonto ».
2. Il se connecte à Qonto et autorise Gestionara. Il ne donne jamais son mot de passe Qonto à Gestionara.
3. De retour dans Gestionara, il saisit l'IBAN qui reçoit les paiements (celui du compte Qonto, de préférence), puis règle la franchise de TVA, l'échéance par défaut et les conditions de paiement. Gestionara vérifie la clé de contrôle de l'IBAN.

Qonto demande une nouvelle connexion tous les 90 jours sans activité. Gestionara l'indique dans les paramètres et sur chaque facture concernée.

## 5. Utilisation au quotidien

1. **Client** : créer le client une fois. Le SIREN est obligatoire pour une entreprise française ; c'est lui qui permet la transmission électronique.
2. **Brouillon** : nouvelle facture, client, lignes (intitulé, quantité, unité, prix HT, TVA). Les dates vides sont remplies à l'émission : aujourd'hui, et l'échéance des paramètres.
3. **Émission** : la facture part chez Qonto, reçoit son numéro, puis est transmise si le client est inscrit au réseau. Elle ne se modifie plus.
4. **Suivi** : déposée, reçue, approuvée, refusée, encaissée... Le statut s'actualise tous les quarts d'heure, ou avec le bouton « Actualiser ».
5. **Paiement** : « Marquer payée » à réception du virement.
6. **Correction** : une facture émise ne se supprime pas. « Faire un avoir » crée un brouillon d'avoir avec toutes les lignes en négatif, à ajuster puis émettre.

Une facture non transmise (client particulier, ou absent de l'annuaire) peut être annulée ; une facture transmise s'annule uniquement par un avoir.

Si la transmission échoue après la création chez Qonto, la facture garde son numéro et le bouton « Réessayer la transmission » la renvoie, sans doublon.

## 6. Qui peut facturer

- **Administrateurs** : tout, y compris connecter la plateforme et régler les paramètres.
- **Autres utilisateurs** : seulement avec la permission Django `voxeling_main.manage_invoices` (« Gérer les factures »), donnée par un superuser dans l'administration Django. Ils créent, émettent et suivent les factures, mais ne touchent pas aux paramètres.

## 7. Factures créées par un module

Un module (hébergement, ventes...) crée une facture brouillon, qu'un utilisateur relit puis émet :

```python
from voxeling_main.invoicing.services import create_draft_invoice
from voxeling_main.models import InvoiceCustomer

invoice = create_draft_invoice(
    customer,  # un InvoiceCustomer
    [{"title": "Séjour du 12 au 15 juillet", "quantity": "3", "unit": "nuit", "unit_price": "75.50", "vat_rate": "10"}],
    source_module="hebergement",
    source_ref=f"reservation-{reservation.pk}",
)
```

- `vat_rate` : `"20"`, `"10"`, `"5.5"`, `"2.1"` ou `"0"` (franchise de TVA uniquement).
- `unit` : `unité`, `heure`, `jour`, `nuit`, `forfait` ou vide.
- `source_ref` permet au module de retrouver sa facture : `Invoice.objects.filter(source_module="hebergement", source_ref=...)`.
- Une erreur de données lève `InvoicingError`, avec un message à afficher tel quel.

Le module n'émet pas la facture lui-même : l'émission est un acte légal, laissé à un utilisateur.

## 8. Ajouter une plateforme

Une plateforme est une classe de `voxeling_main/invoicing/connectors/`, qui hérite de `Connector` (`base.py`) et s'ajoute à `CONNECTORS` (`connectors/__init__.py`).

| Méthode | Rôle |
| --- | --- |
| `is_configured()` | Identifiants de l'application présents sur le serveur |
| `authorize_url(state, redirect_uri)` / `connect(code, redirect_uri, user)` | Connexion OAuth ; les jetons sont chiffrés avec `encrypt()` |
| `issue(invoice, settings)` | Crée la facture ou l'avoir, puis la transmet si possible ; ne crée jamais deux fois (`invoice.remote_id`) |
| `refresh(invoice)` | Statut, numéro, document, cycle de vie (codes 200 à 214) |
| `mark_paid(invoice, paid_at)` / `cancel(invoice)` | Paiement, annulation |
| `received_invoices()` | Factures fournisseurs, en dictionnaires |
| `document_url(attachment_id)` | Adresse temporaire du PDF |

Les appels HTTP passent par `invoicing.http.request_json` (nouvel essai automatique si la plateforme est saturée). Les tests utilisent un faux serveur : voir `FakeQonto` dans `voxeling_main/tests_invoicing.py`.

Tiime n'a pas d'API ouverte aux logiciels tiers, et Iopole facture chaque document : ni l'une ni l'autre n'est branchée en 0.8.

## 9. Limites de la version 0.8

- **Avoirs** : l'API de Qonto crée les avoirs mais ne documente pas leur transmission électronique ; ils sont émis et numérotés chez Qonto, sans transmission par le réseau.
- **E-reporting** : les ventes aux particuliers et à l'étranger, à déclarer à l'administration, ne sont pas transmises (non documenté par Qonto).
- **TVA à 0 %** : seulement pour la franchise en base (art. 293 B du CGI). Les autres exonérations (export, autoliquidation) viendront ensuite.
- **Suivi** : par interrogation toutes les 15 minutes ; les notifications instantanées (webhooks) de Qonto ne sont pas utilisées.
- **Client modifié** : il est recréé chez Qonto à la facture suivante ; les factures déjà émises gardent les anciennes informations, comme la loi l'exige.
- **Essais** : Qonto n'a pas d'environnement de test pour la facturation électronique. Le premier essai se fait sur un vrai compte, avec une petite facture réelle à une entreprise partenaire volontaire.

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `python manage.py invoicing generate-key` | Nouvelle clé pour `GESTIONARA_ENCRYPTION_KEY` |
| `python manage.py invoicing sync` | Suivi des factures et factures reçues (cron toutes les 15 minutes) |
| `python manage.py test voxeling_main` | Tests, dont ceux de la facturation (faux serveur Qonto) |

## Glossaire

| Terme | Définition |
| --- | --- |
| Annuaire | Liste officielle des entreprises et de leur plateforme de réception. Une entreprise absente ne reçoit pas de facture électronique. |
| Avoir | Facture négative qui annule tout ou partie d'une facture émise. |
| Cycle de vie | Suite des statuts d'une facture transmise : déposée, reçue, approuvée, refusée, encaissée... (codes 200 à 214). |
| DSP2 | Directive européenne sur les services de paiement : une licence est exigée pour lire des comptes bancaires ou lancer des paiements pour autrui. |
| E-reporting | Déclaration à l'administration des ventes qui ne passent pas par une facture électronique (particuliers, étranger). |
| Factur-X | Format de facture électronique : un PDF lisible qui contient les données structurées en XML. |
| Franchise en base | Régime des petites entreprises qui ne facturent pas la TVA, avec la mention « TVA non applicable, art. 293 B du CGI ». |
| IBAN | Numéro international de compte bancaire, imprimé sur les factures pour le virement ; ses deux chiffres après le pays sont une clé de contrôle. |
| OAuth | Protocole de connexion : le client autorise Gestionara sur le site de Qonto, sans lui donner son mot de passe. |
| PA | Plateforme agréée par l'État pour émettre et recevoir les factures électroniques (anciennement PDP). |
| SIREN | Numéro à 9 chiffres d'une entreprise française (14 pour un SIRET, qui désigne un établissement). |
