# Sécurité et confidentialité

Le prototype manipule des données d'exploitation du réseau HTB, qui sont sensibles. Il est conçu pour qu'elles ne sortent jamais de la machine de l'utilisateur.

## Ce qui est en place

- **Données réelles uniquement en local.** Le classeur fourni est placé dans `data/raw/`, ignoré par Git (`.gitignore` : `data/raw/`, `*.xlsx`, `*.db`). Le dépôt ne contient que le jeu de démonstration produit par `scripts/make_demo.py` : noms de postes remplacés et contraintes réécrites en textes fictifs. Seule exception, autorisée par EDF (10/12/2026) : les noms affichés des postes, dans `config/noms_postes.csv` (nom officiel du poste source, tiré de l'open data EDF Corse, ou nom de commune pour les postes absents de l'open data).
- **Contrôle automatique.** `scripts/check_install.py` échoue si un fichier de `data/raw/`, un classeur `.xlsx` ou un document `.docx` est suivi par Git. Les tests de `scripts/make_demo.py` vérifient qu'aucun nom non anonymisé ne subsiste dans le jeu de démo.
- **Aucun identifiant dans le code.** Ni mot de passe, ni clé d'API, ni jeton. Les chemins et paramètres sont dans `config/config.yaml`, qui ne contient aucun secret.
- **Aucun échange réseau par défaut.** Pas d'appel externe au lancement, pas de bibliothèque chargée depuis un CDN, pas de télémétrie. Seule exception, à la demande de l'utilisateur : s'il choisit un fond de carte en ligne (OpenStreetMap, OpenTopoMap, plan ou satellite IGN), le navigateur télécharge les images du fond ; le service reçoit la zone regardée, jamais les données du réseau. Le fond par défaut est hors ligne (`tests/web/test_interface.py` le vérifie).
- **Dépendances maîtrisées.** Versions Python figées dans `requirements.txt`, bibliothèques JavaScript copiées dans `web/vendor/`.

## Règles pour l'API et la base (à vérifier avant le gel)

- [x] L'API écoute sur `127.0.0.1` par défaut (valeur par défaut d'Uvicorn, vérifiée au lancement).
- [x] Les dates et les identifiants de lignes reçus sont validés côté serveur : une date mal écrite ou hors des périodes couvertes renvoie 422, une ligne inconnue renvoie 404 (`/constraints/{line_id}`) ou 422 (`/n1`). Une base absente ou vide renvoie 503, jamais de données de remplacement.
- [x] Toutes les requêtes SQL sont paramétrées (`?`), jamais construites par concaténation de chaînes (`src/core/sqlite_state.py`).

Seules les pages servies en local (`localhost` et `127.0.0.1`, port par défaut ou 5500) peuvent appeler l'API depuis un navigateur (CORS), et seulement en lecture (`GET`).

## Point ouvert

Les coordonnées des postes du jeu de démo sont les coordonnées réelles. Décision d'équipe : elles ne sont pas brouillées, car EDF les fournit dans un jeu de référence déjà anonymisé (noms `PosteNN`). La limite est notée dans `docs/limites.md`. Les noms réels des postes, autorisés par EDF le 10/12/2026, sont dans `config/noms_postes.csv` ; aucune autre donnée réelle n'entre dans le dépôt.

## Pour une mise en production (hors périmètre)

Authentification des utilisateurs, chiffrement de la base, journalisation des accès, et import depuis les systèmes d'EDF par un compte de service.
