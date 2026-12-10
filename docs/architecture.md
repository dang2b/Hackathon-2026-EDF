# Architecture

## Vue d'ensemble

```mermaid
flowchart LR
    subgraph Sources
        RAW["Classeur de référence<br/>data/raw/ (local, jamais committé)"]
        DEMO["Jeu de démo anonymisé<br/>data/demo/*.csv"]
    end
    CFG["config/config.yaml<br/>chemins, couleurs, couches, seuils"]

    RAW -- "scripts/make_demo.py" --> DEMO
    RAW -- "scripts/import_data.py" --> DB
    DEMO -- "scripts/import_data.py" --> DB
    DB[("SQLite<br/>data/htb.db")]

    DB --> CORE["src/core<br/>état à t, différence,<br/>contraintes, risques N-1"]
    CORE --> API["src/api (FastAPI)<br/>JSON"]
    CORE --> EXP["src/exports<br/>Word (python-docx)"]
    API --> WEB["web/ (navigateur)<br/>schéma SVG, couches,<br/>popups, comparaison"]
    DEMOJS["web/js/demo-data.js<br/>extrait du jeu de démo"] -. "mode démo, sans API" .-> WEB
    WEB -- "export SVG" --> SVG["fichier .svg"]
    EXP --> DOCX["fichier .docx"]

    CFG -.-> CORE
    CFG -.-> API
    CFG -.-> WEB
```

Tout tourne sur la machine locale : aucun appel réseau au lancement ni pendant l'utilisation. Les bibliothèques JavaScript sont copiées dans `web/vendor/`.

## Les couches

| Couche | Dossier | Rôle | Dépend de |
|---|---|---|---|
| Import | `scripts/` | Lit le classeur réel ou le jeu de démo, remplit la base. Un adaptateur par format isole la structure des fichiers sources. | pandas, `src/db` |
| Stockage | `src/db/`, `data/htb.db` | Base SQLite : postes, lignes, disponibilités horaires (historique et prévisionnel), transits, travaux, contraintes, charges des postes. | sqlite3 |
| Calcul | `src/core/` | État de chaque ligne à un instant t, différence entre deux instants, contraintes d'une ligne ouverte, analyse N-1 sur le graphe des lignes disponibles (postes qui perdraient leur alimentation après la perte d'un second ouvrage). Pur Python, testable seul. | `src/db` |
| API | `src/api/` | Expose le calcul en JSON. Valide les dates et les identifiants de lignes reçus. Aucune logique métier. | FastAPI, `src/core` |
| Interface | `web/` | Schéma SVG, sélecteur date et heure, couches, bascule historique/prévisionnel, comparaison, popups et sous-schémas, consignation virtuelle et alertes N-1, animation, exports SVG et Word. Deux modes : API (`?api=http://127.0.0.1:8000`) ou démo, sans serveur, sur les données de `web/js/demo-data.js`. | API ou `demo-data.js` |
| Exports | `src/exports/` | Document Word de la journée. | python-docx, `src/core` |

**Règle principale :** la logique métier est uniquement dans `src/core`. L'API et l'interface l'appellent, elles ne recalculent rien. C'est ce qui permet de tester le calcul sans navigateur ni serveur.

## Contrat de l'API

| Route | Réponse |
|---|---|
| `GET /network` | Topologie : postes (nom, coordonnées) et lignes (extrémités, circuit). |
| `GET /state?t=` | État de chaque ligne à l'instant t. |
| `GET /diff?t1=&t2=` | Lignes dont l'état change entre t1 et t2. |
| `GET /constraints/{line_id}` | Contraintes de la ligne, et charges des postes concernés. |
| `GET /config` | Paramètres d'affichage de `config/config.yaml` (section `display`) : couleurs, libellés et traits des états, couches, unités. Relus à chaque appel. |
| `GET /n1?t=&line_ids=&added_lines=&added_stations=` | Analyse N-1 à l'instant t, avec en option des lignes consignées virtuellement (séparées par des virgules), des lignes **ajoutées** virtuellement (`PosteA-PosteB`, renforcement simulé, identifiant `+PosteA-PosteB`) et des **postes ajoutés** (`added_stations`, JSON `[{id: "V1", name, lat, lon}]`, validé par `src/core/project.py` selon `analysis.project`) : postes déjà isolés, et pour chaque ligne restante les postes que sa perte isolerait, de la plus critique à la moins critique. Avec un projet, `reinforcement` donne son effet : postes de nouveau alimentés, risques supprimés ou réduits, nombre de lignes critiques avant et après. |
| `GET /export/word?t=&line_ids=&added_lines=&added_stations=` | Document Word de la journée (`rapport-htb.docx`) : schéma, état des lignes (avec les transits en 2025), alertes N-1 décrites et capacité de reprise des postes menacés (`src/core/backup.py`), contraintes des lignes ouvertes. Avec `line_ids` ou `added_lines`, rapport de la simulation (`rapport-htb-simulation.docx`) : lignes marquées « consignation simulée » ou « ligne ajoutée », et effet du renforcement. |
| `GET /transits?t=` | Transit (MW) de chaque ligne à l'heure t, `{"timestamp", "transits": {ligne: MW}}`. Vide hors de 2025, seule année mesurée. |
| `GET /capacities` | Capacités d'accueil des postes sources (open data EDF Corse, Licence Ouverte 2.0), par identifiant de poste. |
| `GET /events?period=historical\|forecast` | Épisodes de coupure de la période (ligne, début, fin incluse, durée) et postes isolés à leur début : repères du curseur de l'année (`src/core/events.py`). |
| `GET /dashboard?period=historical\|forecast&start=&end=` | Tableau de bord de la période (`src/core/dashboard.py`) : indicateurs, bilan mensuel, lignes et postes les plus exposés, lignes critiques, déficits de reprise N-2. `start` et `end` (ISO, heures incluses, facultatifs) limitent l'étude : les coupures à cheval sur une borne sont tronquées, seules les semaines qui recoupent la période comptent pour la reprise. Bornes hors des données ou inversées : 422. Les 16 derniers calculs restent en mémoire jusqu'au prochain import. |
| `GET /export/dashboard?period=&start=&end=` | Même tableau de bord en classeur Excel (`src/exports/dashboard_xlsx.py`, openpyxl) : feuilles Synthèse, Mois, Lignes coupées, Postes isolés, Lignes critiques, Reprise N-2. |
| `GET /antenna` | Postes en antenne : charge des 52 semaines et limites de reprise N-2 hiver et été (`null` si absente de la source). |

Erreurs : 422 pour une date invalide ou hors des périodes couvertes, ou une ligne inconnue dans `/n1` ; 404 pour une ligne inconnue dans `/constraints` ; 503 si la base est absente ou vide.

Le contrat JSON détaillé est fixé entre les rôles Logique et Interface. Voir `src/api/app.py` ; la documentation interactive est sur `/docs` quand l'API tourne. L'API écoute sur `127.0.0.1` et n'utilise que des requêtes SQL paramétrées (voir [`securite.md`](securite.md)).

## Modèle de données

Défini dans [`src/db/schema.sql`](../src/db/schema.sql). Les horodatages sont stockés au format ISO `YYYY-MM-DD HH:MM:SS`. La disponibilité d'une ligne vaut 1 (sous tension) ou 0 (consignée). Les colonnes `source = 'histo'` et `source = 'prev'` séparent l'historique du prévisionnel dans la même table.

## Paramétrage

`config/config.yaml` contient les chemins (classeur réel, jeu de démo, base, noms des postes, open data), les paramètres du jeu de démo et l'affichage (couleurs, libellés et traits des états, couches, unités), servi par `GET /config`. `config/noms_postes.csv` donne le nom affiché de chaque poste. On change le comportement sans toucher au code.

## Qualité

- Tests : `tests/core/` (cas limites du calcul), `tests/api/` (réponses JSON), `tests/exports/` (SVG et Word), `tests/scripts/` (import, jeu de démo, vérification d'installation), `tests/web/` (fichiers de l'interface, aucune ressource externe, données de démo à jour), `tests/test_demo_scenario.py` (test de bout en bout : joue chaque étape de la démo à travers l'API).
- `scripts/check_install.py` vérifie l'installation sur chaque machine (OS, Python, dépendances, données réelles et documents EDF hors de Git, tests).

Les briques, leurs versions et les formats d'entrée et de sortie sont détaillés dans [`ecosysteme.md`](ecosysteme.md).
