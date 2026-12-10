# Sécurité et confidentialité

Le prototype manipule des données d'exploitation du réseau HTB, qui sont sensibles. Il est conçu pour qu'elles ne sortent jamais de la machine de l'utilisateur.

- **Données réelles uniquement en local.** Le classeur fourni est placé dans `data/raw/`, ignoré par Git (`.gitignore` : `data/raw/`, `*.xlsx`, `*.db`). Le dépôt ne contient que le jeu de démonstration anonymisé produit par `scripts/make_demo.py` : noms de postes remplacés, coordonnées manquantes inventées, contraintes réécrites en textes fictifs.
- **Contrôle automatique.** `scripts/check_install.py` échoue si un fichier de `data/raw/` est suivi par Git. Les tests de `scripts/make_demo.py` vérifient qu'aucun nom non anonymisé ne subsiste dans le jeu de démo.
- **Aucun identifiant dans le code.** Le prototype n'utilise ni mot de passe, ni clé d'API, ni jeton. Les chemins et paramètres sont dans `config/config.yaml`, qui ne contient aucun secret.
- **Aucun échange réseau.** Pas d'appel externe au lancement ni pendant l'utilisation, pas de bibliothèque chargée depuis un CDN, pas de télémétrie. Le serveur FastAPI écoute uniquement sur la machine locale (`127.0.0.1`).
- **Dépendances maîtrisées.** Les versions des paquets Python sont figées dans `requirements.txt`, et les bibliothèques JavaScript sont copiées dans `web/vendor/`.

**Pour une mise en production** (hors périmètre du hackathon) : authentification des utilisateurs, chiffrement de la base, journalisation des accès, et import depuis les systèmes d'EDF par un compte de service.
