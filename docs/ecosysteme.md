# Écosystème technique

Briques utilisées, versions, et formats d'entrée et de sortie. Les versions Python sont figées dans [`requirements.txt`](../requirements.txt).

## Briques

| Brique | Version | Rôle |
|---|---|---|
| Python | 3.11 minimum | Langage de l'import, du calcul, de l'API et des exports. Testé sous 3.13 (Linux) et 3.15 (macOS). |
| pandas | 3.1.2 | Lecture du classeur Excel et des CSV, mise en forme des données à l'import. |
| openpyxl | 3.1.5 | Lecture des fichiers `.xlsx` par pandas ; export du tableau de bord en Excel. |
| PyYAML | 6.0.4 | Lecture de `config/config.yaml`. |
| SQLite | inclus dans Python | Base locale, sans serveur (`data/htb.db`). |
| FastAPI | 0.166.0 | API JSON entre le calcul et l'interface. |
| Uvicorn | 0.56.0 | Serveur HTTP local de l'API. |
| python-docx | 1.2.0 | Génération du document Word de la journée. |
| Pillow | 13.0.0 | Dessin du schéma du réseau (PNG) inséré dans le document Word : proportions géographiques, noms des postes, légende. Police Inter embarquée (`web/vendor/fonts/`). |
| pytest | 9.2.0 | Tests automatisés. |
| httpx | 0.29.0 | Client HTTP des tests de l'API. |
| HTML, CSS, JavaScript | sans bibliothèque | Interface (`web/`) : schéma en SVG dessiné directement, sans outil de construction ni dépendance externe. |
| Polices Inter et Barlow Semi Condensed | licence OFL | Copiées dans `web/vendor/fonts/`, aucune police chargée depuis Internet. |

Aucune brique n'appelle de service externe : tout fonctionne hors ligne.

## Formats d'entrée

| Format | Fichier | Contenu |
|---|---|---|
| Excel `.xlsx` | `data/raw/reseau_et_contraintes_reference.xlsx` (local, jamais committé) | Classeur de référence EDF, 8 feuilles. Décrit dans `AGENTS.md`, section 4. |
| CSV (UTF-8, séparateur virgule) | `config/noms_postes.csv` | Nom affiché de chaque poste (`poste,nom,poste_source`). |
| CSV (UTF-8, séparateur virgule) | `data/demo/*.csv` | Jeu de démo anonymisé : un fichier par feuille, même structure que le classeur. |
| YAML | `config/config.yaml` | Chemins, paramètres du jeu de démo, affichage (couleurs, libellés, couches, unités). |

## Formats de sortie

| Format | Produit par | Contenu |
|---|---|---|
| CSV (UTF-8, séparateur virgule) | `scripts/make_demo.py` | Jeu de démo anonymisé `data/demo/`, à partir du classeur réel. |
| SQLite `.db` | `scripts/create_db.py`, `scripts/import_data.py` | Base du réseau, schéma dans `src/db/schema.sql`. Données horaires au format long : environ 1,3 million de rangées. |
| JSON | API FastAPI | Topologie, état à t, différence, contraintes, risques N-1. |
| SVG | Interface web | Schéma affiché, avec les couches visibles. |
| Word `.doc` (MHTML) | Interface web, mode démo sans API | Document de la journée composé dans le navigateur, ouvert par Word. |
| PDF, PNG | Interface web | Schéma affiché, prêt à imprimer ou en image. |
| Excel `.xlsx` | `src/exports/dashboard_xlsx.py` | Tableau de bord d'une période choisie : une feuille par tableau, noms des postes affichés. |
| CSV (UTF-8, séparateur point-virgule) | Interface web, mode démo sans API | Même tableau de bord, une section par tableau, lisible par Excel. |
| Word `.docx` | `src/exports/` | Document de la journée ou d'une simulation : schéma, état des lignes et transits, alertes N-1 décrites, capacités de reprise, contraintes. |

## Open data

Sources ouvertes embarquées dans le dépôt, sans appel réseau pendant l'utilisation, et citées dans le README :

| Source | Licence | Fichier | Usage |
|---|---|---|---|
| Open Data EDF Corse (opendata.edf.fr), « Capacités d'accueil du réseau - Corse », EDF SEI | Licence Ouverte 2.0 | `data/open_data/capacites_accueil_corse.csv` (rafraîchi par `scripts/fetch_open_data.py`) | Noms officiels des postes sources et capacité d'accueil affichée dans le panneau d'un poste (`GET /capacities`). |
| geo.api.gouv.fr, contours des communes (IGN, INSEE) | Licence Ouverte 2.0 | — (calcul ponctuel) | Commune de chaque poste, pour vérifier la correspondance des noms. |
| Open-Meteo, archive historique 2025 | CC BY 4.0 | `web/js/demo-meteo.js` | Météo au milieu de chaque ligne, capacité dynamique. |
| IGN, contour des départements 2A et 2B (france-geojson) | Licence ouverte | `web/js/corse-contour.js` | Fond de carte du schéma. |
