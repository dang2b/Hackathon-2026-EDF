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

    DB --> CORE["src/core<br/>état à t, différence,<br/>contraintes"]
    CORE --> API["src/api (FastAPI)<br/>JSON"]
    CORE --> EXP["src/exports<br/>Word (python-docx)"]
    API --> WEB["web/ (navigateur)<br/>schéma SVG, couches,<br/>popups, comparaison"]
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
| Calcul | `src/core/` | État de chaque ligne à un instant t, différence entre deux instants, contraintes d'une ligne ouverte. Pur Python, testable seul. | `src/db` |
| API | `src/api/` | Expose le calcul en JSON. Aucune logique métier. | FastAPI, `src/core` |
| Interface | `web/` | Schéma SVG, sélecteur date et heure, couches, bascule historique/prévisionnel, comparaison, popups, export SVG. | API |
| Exports | `src/exports/` | Document Word de la journée. | python-docx, `src/core` |

**Règle principale :** la logique métier est uniquement dans `src/core`. L'API et l'interface l'appellent, elles ne recalculent rien. C'est ce qui permet de tester le calcul sans navigateur ni serveur.

## Contrat de l'API

| Route | Réponse |
|---|---|
| `GET /network` | Topologie : postes (nom, coordonnées) et lignes (extrémités, circuit). |
| `GET /state?t=` | État de chaque ligne à l'instant t. |
| `GET /diff?t1=&t2=` | Lignes dont l'état change entre t1 et t2. |
| `GET /constraints/{line_id}` | Contraintes de la ligne, et charges des postes concernés. |

Le contrat JSON détaillé est fixé entre les rôles Logique et Interface. Voir `src/api/` une fois écrit.

## Modèle de données

Défini dans [`src/db/schema.sql`](../src/db/schema.sql). Les horodatages sont stockés au format ISO `YYYY-MM-DD HH:MM:SS`. La disponibilité d'une ligne vaut 1 (sous tension) ou 0 (consignée). Les colonnes `source = 'histo'` et `source = 'prev'` séparent l'historique du prévisionnel dans la même table.

## Paramétrage

`config/config.yaml` contient les chemins (classeur réel, jeu de démo, base) et les paramètres d'anonymisation. Les couleurs d'état, les couches et les seuils y seront ajoutés : on change le comportement sans toucher au code.

## Qualité

- Tests : `tests/core/` (cas limites du calcul), `tests/api/` (réponses JSON), `tests/exports/` (SVG et Word), `tests/scripts/` (import, jeu de démo, vérification d'installation), `tests/test_demo_scenario.py` (le jeu de démo contient bien ce que montre la démo).
- `scripts/check_install.py` vérifie l'installation sur chaque machine (OS, Python, dépendances, données réelles hors de Git, tests).
