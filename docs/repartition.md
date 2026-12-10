# Répartition des tâches

Quatre rôles, une personne par rôle. Le dépôt Git est tenu par une personne.

## 1. Données

- **J1 9h–10h** : `.gitignore` (dont `data/raw/`), `requirements.txt` aux versions figées, arborescence du dépôt.
- **J1 10h–12h** : lire le fichier d'export et la base d'historique dès leur arrivée. Écrire le schéma SQLite (lignes, postes, transformateurs, historique, travaux, contraintes) et le **figer avec Logique avant 12h**.
- **J1 10h–12h (plan B)** : `scripts/make_demo.py` génère un jeu synthétique anonymisé dans `data/demo/`, pour débloquer tout le monde.
- **J1 14h–18h** : `scripts/create_db.py`, puis `scripts/import_data.py` avec un adaptateur par format (historique et export des travaux).
- **J1 19h–22h** : `config/` (couleurs d'état, couches, chemins, seuils), puis les tests d'import.
- **J2 9h–12h** : scripts de paramétrage documentés, fichier des coordonnées ou de la disposition des postes pour le schéma, couche transits si une source existe.

## 2. Logique et API

- **J1 10h–12h** : squelette FastAPI. **Contrat JSON figé avec Interface** : `/state?t=`, `/diff?t1=&t2=`, `/constraints/{line_id}`, `/network` (topologie).
- **J1 14h–18h** : `src/core/state.py`, l'état de chaque ligne à t (historique si t est passé, travaux prévus sinon), avec les tests des cas limites (chevauchements, changement d'heure, ligne sans historique).
- **J1 19h–22h** : `src/core/diff.py` et `src/core/constraints.py`, avec leurs tests.
- **J2 9h–12h** : `src/exports/word.py` (python-docx : schéma de la journée, contraintes, sous-schémas), une route d'export, les tests `tests/api/` et `tests/exports/`.

## 3. Interface

- **J1 10h–12h** : `web/index.html`, schéma SVG construit sur un JSON factice conforme au contrat, bibliothèques copiées dans `web/vendor/`.
- **J1 14h–18h** : lignes colorées par état et sélecteur date et heure branchés sur `/state`. **Point d'étape à 18h.**
- **J1 19h–22h** : couches activables (lignes, postes et noms, transformateurs) et bascule historique/prévisionnel.
- **J2 9h–12h** : vue de comparaison, popups et sous-schémas des postes pour les lignes ouvertes, bouton d'export SVG et bouton d'export Word.
- **Bonus après 12h, seulement si tout le reste est validé** : animation temporelle.

## 4. Pitch et qualité

- **J1 9h–10h** : vérifier l'installation sur les 4 machines (OS, version de Python, `pytest` qui passe).
- **J1 journée** : lever les questions ouvertes (format Word imposé, transits, sens du classement du jury, open data Corsica) et choisir le scénario de démo : une date historique, une bascule, une comparaison.
- **J1 19h–22h** : premières slides (6 diapositives) et `docs/architecture.md`.
- **J2 9h–12h** : README d'installation, `docs/limites.md`, paragraphe sur la sécurité (point G : données locales, pas d'identifiants en dur).
- **J2 12h–14h30** : vidéo de démo de secours, test d'installation sur un clone propre, slides finales.
- **J2 14h30–15h30** : répétition chronométrée et test sur la machine de présentation.

## Dépendances clés

- Schéma de la base (Données et Logique) et contrat JSON (Logique et Interface) figés avant 12h le jour 1.
- Le jeu de démo synthétique débloque Logique et Interface si les vraies données tardent.
