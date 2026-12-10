# Sécurité et confidentialité

Le prototype manipule des données d'exploitation du réseau HTB, qui sont sensibles. Il est conçu pour qu'elles ne sortent jamais de la machine de l'utilisateur.

## Ce qui est en place

- **Données réelles uniquement en local.** Le classeur fourni est placé dans `data/raw/`, ignoré par Git (`.gitignore` : `data/raw/`, `*.xlsx`, `*.db`). Le dépôt ne contient que le jeu de démonstration produit par `scripts/make_demo.py` : noms de postes remplacés et contraintes réécrites en textes fictifs.
- **Contrôle automatique.** `scripts/check_install.py` échoue si un fichier de `data/raw/`, un classeur `.xlsx` ou un document `.docx` est suivi par Git. Les tests de `scripts/make_demo.py` vérifient qu'aucun nom non anonymisé ne subsiste dans le jeu de démo.
- **Aucun identifiant dans le code.** Ni mot de passe, ni clé d'API, ni jeton. Les chemins et paramètres sont dans `config/config.yaml`, qui ne contient aucun secret.
- **Aucun échange réseau.** Pas d'appel externe au lancement ni pendant l'utilisation, pas de bibliothèque chargée depuis un CDN, pas de télémétrie.
- **Dépendances maîtrisées.** Versions Python figées dans `requirements.txt`, bibliothèques JavaScript copiées dans `web/vendor/`.

## Règles pour l'API et la base (à vérifier avant le gel)

- [ ] L'API écoute sur `127.0.0.1` par défaut.
- [ ] Les dates et les identifiants de lignes reçus sont validés côté serveur : format de date, ligne existante. Une valeur invalide renvoie une erreur 4xx, jamais une erreur 500.
- [ ] Toutes les requêtes SQL sont paramétrées (`?`), jamais construites par concaténation de chaînes.

## Point ouvert

Les coordonnées des postes du jeu de démo sont les coordonnées réelles. Décision d'équipe : elles ne sont pas brouillées, car EDF les fournit dans un jeu de référence déjà anonymisé (noms `PosteNN`). La limite est notée dans `docs/limites.md`.

## Pour une mise en production (hors périmètre)

Authentification des utilisateurs, chiffrement de la base, journalisation des accès, et import depuis les systèmes d'EDF par un compte de service.
