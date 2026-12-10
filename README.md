# Hackathon-2026-EDF

Prototype de visualisation dynamique et temporelle du réseau HTB corse : l'état du réseau à une date et une heure données, en historique ou en prévisionnel. Les données du dépôt sont anonymisées.

## Installation

Prérequis : Python 3.11 ou plus récent, et Git. Le prototype fonctionne hors ligne une fois installé.

### 1. Récupérer le dépôt

```bash
git clone <url-du-depot>
cd Hackathon-2026-EDF
```

### 2. Créer l'environnement virtuel et installer les dépendances

macOS et Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell refuse d'exécuter le script d'activation, lancer une fois `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3. Vérifier l'installation

Avec l'environnement virtuel activé :

```bash
python scripts/check_install.py
```

Le script affiche le système, la version de Python, les dépendances installées par rapport à `requirements.txt`, la présence de la configuration et du jeu de démo, vérifie qu'aucune donnée réelle ni document EDF (`data/raw/`, `.xlsx`, `.docx`) n'est suivi par Git, puis lance les tests. Il se termine par « Installation complète. » si tout est bon. Option `--no-tests` pour sauter les tests.

En cas d'échec :

| Message | Correction |
|---|---|
| `absent (attendu X)` | L'environnement virtuel n'est pas activé, ou `pip install -r requirements.txt` n'a pas été lancé. |
| `X installé, Y attendu` | `python -m pip install -r requirements.txt` pour remettre les versions figées. |
| `Python … minimum requis` | Installer Python 3.11 ou plus récent, puis recréer `.venv`. |
| `Données sensibles hors de Git` en échec | Des données réelles ou des documents EDF sont suivis par Git : `git rm --cached <fichier>` pour chaque fichier listé, et prévenir l'équipe. |

## Données

### D'où viennent les données

EDF fournit un classeur Excel de référence de 8 feuilles : postes et coordonnées, lignes, disponibilité horaire des lignes (historique 2025 et prévisionnel 2027), travaux prévus en 2027, transits 2025, contraintes des lignes, consommation et capacité de reprise des postes. Le détail est dans `AGENTS.md`, section 4.

- `data/raw/` : le classeur réel, uniquement en local, jamais committé (ignoré par Git).
- `data/demo/` : le jeu de démonstration anonymisé, versionné. Un CSV par feuille, même structure que le classeur.

### Préparer la base (à faire une fois)

Avec l'environnement virtuel activé, depuis la racine du dépôt :

```bash
python scripts/create_db.py      # crée la base vide data/htb.db
python scripts/import_data.py    # la remplit avec le jeu de démo (environ 10 s)
```

La base `data/htb.db` n'est pas versionnée : chacun la recrée en local. Relancer `import_data.py` remplace les données, sans doublons.

Sans base, ou avec une base vide, l'API répond une erreur 503 qui rappelle ces deux commandes : elle ne sert jamais de données de remplacement. Une date hors des périodes couvertes (2025 pour l'historique, 2027 pour le prévisionnel) renvoie une erreur 422 qui indique ces périodes.

### Les trois scripts

| Script | Rôle | Options |
|---|---|---|
| `scripts/create_db.py` | Crée la base SQLite selon le schéma `src/db/schema.sql` (8 tables). Sans effet sur une base existante. | `--db CHEMIN`, `--force` pour repartir d'une base vide |
| `scripts/import_data.py` | Lit le jeu de démo ou le classeur, passe les données horaires au format long (une rangée par heure et par ligne), contrôle la cohérence des travaux prévus, puis remplit la base. | `--source CLASSEUR_OU_DOSSIER` (défaut : `data/demo`), `--db CHEMIN` |
| `scripts/make_demo.py` | Produit `data/demo/` à partir du classeur réel : renomme les postes au nom réel, invente les coordonnées manquantes, remplace les textes de contraintes par des textes fictifs. Résultat reproductible. | `--source CLASSEUR`, `--output DOSSIER` |

Les chemins par défaut sont lus dans `config/config.yaml`.

### Travailler avec le classeur réel

1. Copier le classeur dans `data/raw/reseau_et_contraintes_reference.xlsx`.
2. Pour importer les données réelles en local : `python scripts/import_data.py --source data/raw/reseau_et_contraintes_reference.xlsx`.
3. Pour régénérer le jeu de démo : `python scripts/make_demo.py`, puis vérifier le diff de `data/demo/` avant de committer.

Ne jamais committer le classeur ni une base remplie avec les données réelles.

### Tables de la base

| Table | Contenu |
|---|---|
| `stations` | postes, latitude et longitude |
| `lines` | lignes, avec leurs deux postes et leur circuit (`A`, `B` ou vide) |
| `line_availability` | disponibilité horaire (1 sous tension, 0 consignée), `source` = `histo` ou `prev` |
| `line_power` | transits horaires 2025 |
| `outage_events` | travaux prévus : ligne, début, fin, durée |
| `line_constraints` | contraintes textuelles par ligne |
| `station_load` | consommation par poste et par semaine |
| `station_backup_limit` | capacité de reprise N-2 par poste, hiver et été |

Horodatages au format texte `YYYY-MM-DD HH:MM:SS`. Le découpage des noms de lignes (`PosteA-PosteB_X`) est dans `src/naming.py`.

## Lancer l'application

Après avoir préparé la base (voir plus haut), avec l'environnement virtuel activé :

```bash
python -m uvicorn src.api.app:app
```

L'API écoute sur `http://127.0.0.1:8000`, uniquement sur la machine locale. La liste des routes et un formulaire pour les essayer sont sur `http://127.0.0.1:8000/docs`.

**Si le port 8000 est déjà pris** (message `address already in use` au lancement), choisir un autre port, par exemple 8001 :

```bash
python -m uvicorn src.api.app:app --port 8001
```

et utiliser ce même port partout ensuite (`http://127.0.0.1:8001/docs`, et `?api=http://127.0.0.1:8001` pour l'interface). Attention : si un autre programme occupe déjà le port 8000, ouvrir `http://127.0.0.1:8000` interroge ce programme et non notre API ; les erreurs 404 obtenues alors ne viennent pas du prototype.

Si la base n'a pas été préparée, chaque route répond une erreur 503 qui rappelle les deux commandes à lancer (voir « Préparer la base »).

## Interface

L'interface est dans `web/` : HTML, CSS et JavaScript sans outil de construction ni dépendance externe. Elle fonctionne hors ligne.

### Lancer l'interface

- **Mode démo (sans API ni base)** : ouvrir `web/index.html` dans un navigateur (double-clic). Les données viennent de `web/js/demo-data.js`, un extrait **fictif** du jeu anonymisé `data/demo/`.
- **Mode API** (celui à montrer en démonstration) : dans un premier terminal, lancer l'API (`python -m uvicorn src.api.app:app`) ; dans un second, servir `web/` sur le port 5500 (`python -m http.server 5500 -b 127.0.0.1 -d web`, ou Live Server de VS Code), puis ouvrir `http://127.0.0.1:5500/?api=http://127.0.0.1:8000`. Le badge en haut de la page doit indiquer « Mode API ». L'interface lit alors `/config`, `/network`, `/state`, `/diff`, `/constraints/{line_id}`, `/n1`, `/transits` et `/antenna`, et le bouton Export Word télécharge le document de `/export/word`.

| Port | Rôle | Modifiable ? |
|---|---|---|
| 8000 | API (FastAPI) | Oui : `--port` au lancement d'uvicorn, et le même port dans `?api=` |
| 5500 | Interface (`web/`) | Non sans modifier l'API : c'est l'origine autorisée par l'API (CORS, `src/api/app.py`) |

### Ce que fait l'interface

| Écran | Fonctions |
|---|---|
| **Réseau à l'instant** | Schéma SVG du réseau (postes placés par leurs coordonnées), lignes colorées selon l'état (couleurs, libellés et traits lus dans `config/config.yaml`, section `display`) ; sélecteur date et heure utilisable au clavier ; bascule historique 2025 / prévisionnel 2027 ; couches activables (lignes, postes, noms, alertes N-1, transits) ; zoom (boutons, molette, glisser) ; légende |
| Popups | Clic sur une ligne ouverte : état, période, contraintes, sous-schémas des deux postes (départs ouverts ou fermés) |
| Consignation virtuelle et N-1 | Clic sur des lignes pour les consigner virtuellement ; postes isolés et lignes critiques (dont la perte isolerait des postes) signalés sur le schéma et listés |
| **Comparaison** | Deux instants A et B : lignes qui changent d'état mises en évidence sur le schéma et listées ; survol ou clic pour les repérer |
| Exports | Schéma en SVG ; document Word de la journée (schéma, lignes ouvertes et contraintes, risques N-1) |
| Animation | Lecture qui fait défiler le réseau par pas de 1 h, 6 h ou 1 jour |

Raccourcis : ← → une heure, Maj + ← → un jour, espace pour l'animation, + − 0 pour le zoom, Échap ferme une popup.

### Fichiers

| Fichier | Rôle |
|---|---|
| `web/index.html`, `web/css/app.css` | Page et style |
| `web/js/app.js` | Écrans, panneaux, popups, animation |
| `web/js/map.js` | Schéma SVG, couches, zoom, export SVG |
| `web/js/substation.js` | Sous-schémas des postes, capacité de reprise des postes en antenne |
| `web/js/exports.js` | Exports SVG et Word |
| `web/js/api.js` | Accès aux données : mode démo ou mode API |
| `web/js/demo-engine.js`, `web/js/demo-data.js` | Réponses du mode démo, au format du contrat de l'API |
| `web/js/time.js` | Dates et heures |

`tests/web/test_interface.py` vérifie que les fichiers chargés existent, qu'aucune ressource ne vient d'internet, que les données de démo correspondent au jeu anonymisé et que la copie de la configuration d'affichage est à jour.

## Paramétrage

Tout le paramétrage est dans `config/config.yaml`, modifiable sans toucher au code. Recharger la page (ou relancer l'API) suffit pour voir le changement.

| Section | Ce qu'elle règle |
|---|---|
| `paths` | Emplacement du classeur réel, du jeu de démo et de la base SQLite. |
| `demo` | Génération du jeu de démo : graine aléatoire, motif des noms anonymisés, décimales. |
| `display.line_states` | Libellé, couleur et trait (`dash`) de chaque état de ligne : `energized`, `out_of_service`, `degraded`, `virtual_outage`, `unknown`. |
| `display.stations`, `display.line_width` | Couleur, rayon et taille du nom des postes ; épaisseur des lignes. |
| `display.n1` | Couleurs et libellés des alertes N-1 (ligne critique, poste isolé). |
| `display.diff` | Couleurs et libellés de la comparaison de deux instants. |
| `display.layers` | Couches proposées dans l'interface, leur ordre et leur visibilité au chargement. |
| `display.units` | Unités affichées (puissance en MW). |

Exemple : pour afficher les lignes consignées en rouge vif, remplacer la couleur de `out_of_service` :

```yaml
display:
  line_states:
    out_of_service:
      color: "#FF0000"
```

Les couleurs s'écrivent au format `#RRGGBB`. La palette par défaut (Okabe-Ito) reste lisible par les daltoniens, et chaque état a son propre trait pour ne pas reposer sur la seule couleur. Une configuration invalide (couleur mal écrite, couche en double, libellé manquant) est signalée au chargement par `load_display()` de `src/config.py`, avec la clé fautive.
