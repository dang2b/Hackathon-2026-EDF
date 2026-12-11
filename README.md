# Hackathon-2026-EDF

Prototype de visualisation dynamique et temporelle du réseau HTB corse : l'état du réseau à une date et une heure données, en historique ou en prévisionnel. Les données du dépôt sont anonymisées, sauf les noms réels des postes, autorisés par EDF et paramétrés dans `config/noms_postes.csv`.

> **Prototype pédagogique** (consigne d'EDF) : textes de contraintes fictifs, unités et conventions à valider. Il ne doit pas guider des manœuvres réelles.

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
python scripts/import_data.py    # la remplit avec le jeu de démo (environ 15 s)
```

La base `data/htb.db` n'est pas versionnée : chacun la recrée en local. Relancer `import_data.py` remplace les données, sans doublons.

Sans base, ou avec une base vide, l'API répond une erreur 503 qui rappelle ces deux commandes : elle ne sert jamais de données de remplacement. Une date hors des périodes couvertes (2025 pour l'historique, 2027 pour le prévisionnel) renvoie une erreur 422 qui indique ces périodes.

### Les trois scripts

| Script | Rôle | Options |
|---|---|---|
| `scripts/create_db.py` | Crée la base SQLite selon le schéma `src/db/schema.sql` (8 tables). Sans effet sur une base existante. | `--db CHEMIN`, `--force` pour repartir d'une base vide |
| `scripts/import_data.py` | Lit le jeu de démo ou le classeur, passe les données horaires au format long (une rangée par heure et par ligne), contrôle la cohérence des travaux prévus, puis remplit la base. | `--source CLASSEUR_OU_DOSSIER` (défaut : `data/demo`), `--db CHEMIN` |
| `scripts/make_demo.py` | Produit `data/demo/` à partir du classeur réel : rattache les postes au nom réel à leur identifiant (`demo.station_aliases`, sinon nouvel identifiant aux coordonnées inventées), remplace les textes de contraintes par des textes fictifs. Résultat reproductible. | `--source CLASSEUR`, `--output DOSSIER` |

Les chemins par défaut sont lus dans `config/config.yaml`.

**Intégrer un projet de réseau à la base.** Dans l'interface (Éditer, Projet ▾, Exporter le projet), enregistrer le fichier sous `data/ajouts_reseau.json`, puis relancer `python scripts/import_data.py`. Les postes et lignes **physiques** deviennent de vrais éléments du réseau : chaque poste reçoit le premier identifiant `PosteNN` libre (toujours le même pour un même fichier), son nom est ajouté à `config/noms_postes.csv`, et chaque nouvelle ligne est sous tension à toutes les heures. Les éléments virtuels et les modifications de tracé ne sont pas intégrés (avertissement). Option `--ajouts FICHIER` pour un autre fichier.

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

### Déployer sur un serveur Linux (optionnel)

Le prototype tourne en local par défaut. Pour le rendre accessible depuis d'autres postes d'un réseau interne :

1. Installer le dépôt sur le serveur comme ci-dessus (Python 3.11 ou plus, `pip install -r requirements.txt`), puis préparer la base.
2. Indiquer l'adresse de l'interface dans `config/config.yaml`, par exemple `api: allowed_origins: ["http://serveur:5500"]`. Sans cela, le navigateur refuse les réponses de l'API.
3. Lancer l'API en écoutant sur le réseau : `python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000`.
4. Servir l'interface : `python3 -m http.server 5500 -d web`, puis ouvrir `http://serveur:5500/?api=http://serveur:8000`.

Pour un service permanent, placer ces deux commandes dans un service systemd, ou servir `web/` et l'API derrière un serveur web (nginx) en HTTPS.

**Attention** : le prototype n'a ni authentification ni chiffrement. Ne l'exposer que sur un réseau interne de confiance, jamais sur Internet. L'API reste en lecture seule (requêtes GET).

## Interface

L'interface est dans `web/` : HTML, CSS et JavaScript sans outil de construction. Sa seule bibliothèque, Leaflet (carte), est copiée dans `web/vendor/leaflet/`. Elle fonctionne hors ligne : le fond de carte par défaut, les communes et les EPCI sont embarqués. Les fonds en ligne (plan OpenStreetMap, plan IGN, satellite IGN) sont des options qui demandent une connexion.

### Lancer l'interface

- **Mode démo (sans API ni base)** : ouvrir `web/index.html` dans un navigateur (double-clic). Les données viennent de `web/js/demo-data.js`, un extrait **fictif** du jeu anonymisé `data/demo/`.
- **Mode API** (celui à montrer en démonstration) : dans un premier terminal, lancer l'API (`python -m uvicorn src.api.app:app`) ; dans un second, servir `web/` sur le port 5500 (`python -m http.server 5500 -b 127.0.0.1 -d web`, ou Live Server de VS Code), puis ouvrir `http://127.0.0.1:5500/?api=http://127.0.0.1:8000`. Sans `?api=`, une pastille « Mode démo · données fictives » s'affiche en haut à droite ; en mode API, elle disparaît. L'interface lit alors `/config`, `/network`, `/state`, `/diff`, `/constraints/{line_id}`, `/n1`, `/transits` et `/antenna`, et le menu « Exporter » → Word télécharge le document de `/export/word`.

| Port | Rôle | Modifiable ? |
|---|---|---|
| 8000 | API (FastAPI) | Oui : `--port` au lancement d'uvicorn, et le même port dans `?api=` |
| 5500 | Interface (`web/`) | Non sans modifier l'API : c'est l'origine autorisée par l'API (CORS, `src/api/app.py`) |

### Ce que fait l'interface

L'interface suit la **charte graphique d'EDF** (bleu foncé `#001A70`, bleu moyen `#1057C8`, orange `#FE5815`) dans une mise en page inspirée de la carte PRIMAIR de Qualitair Corse : barre de navigation en haut, étiquettes en capitales, thème clair ou sombre (bouton en haut à droite, mémorisé). La police d'EDF étant propriétaire, l'interface utilise Plus Jakarta Sans et Work Sans (licence OFL), servies depuis `web/vendor/fonts/` ; le logo est un soleil stylisé, pas le logo officiel.

**La page Carte du réseau suit l'ordre de l'énoncé.** En haut, la recherche, la simulation, la météo et « Exporter ». En bas de la carte, une barre réunit la **date et l'heure de l'état affiché** (historique 2025 ou prévisionnel 2027, pas d'une heure ou d'un jour, lecture animée) et, juste dessous, le **curseur temporel**, qui fait glisser l'instant heure par heure (souris ou flèches du clavier). La **molette** zoome autour du pointeur, de l'année au mois, à la semaine et au jour (boutons Année, Mois, Semaine, Jour en raccourci) ; **Maj + molette** fait défiler la fenêtre. Les graduations s'adaptent (mois, jours, heures) ; au-dessus, un **repère par coupure** (largeur = durée), rouge quand des postes sont isolés à ce moment : un clic sur un repère amène au début de la coupure, le survol donne la ligne, les dates et les postes isolés. À gauche, l'**état du réseau** en quatre chiffres, puis les **lignes ouvertes avec leurs contraintes** affichées directement (consignées, en état spécial ou ouvertes en simulation) et, dans un second onglet, les risques N-1. En bas à gauche de la carte, le bouton **Légende** affiche les couleurs des états ; repliée au premier lancement, elle garde ensuite l'état choisi. Un clic sur une ligne ou un poste ouvre sa **fiche** à droite : état, période, contraintes et **sous-schémas des postes**.

**La carte occupe tout l'écran** sur les pages Carte du réseau et Comparer ; les panneaux flottent par-dessus et se replient, le bouton « carte seule » (ou la touche F) les masque tous, et la carte se cadre toute seule dans la place laissée libre. Le découpage (communes, EPCI) et les fonds de carte se choisissent dans le menu Couches.

**Les postes portent leur nom officiel** (`config/noms_postes.csv`, copié dans `web/js/noms-postes.js`), le même que l'API, le rapport Word et la notice EDF : « Sagone », « Loreto », « Corscia »… Leur **commune**, calculée à partir des coordonnées et des contours embarqués, apparaît dans l'infobulle et la fiche du poste ; un poste sans nom officiel prend le nom de sa commune. L'identifiant `PosteNN` reste visible dans le détail et dans la recherche.

| Page | Fonctions |
|---|---|
| **Réseau à l'instant** | Barre du temps (Historique 2025 / Prévisionnel 2027, ‹ › une heure, « » un jour, saisie directe, lecture ▶, bascule d'année) ; **carte interactive** (Leaflet) du réseau, lignes colorées selon l'état (`config/config.yaml`, section `display`) ; chiffres clés (coupées, dégradées, contraintes, postes isolés) ; couches (lignes, postes, noms, alertes N-1, transits, risques météo) ; zoom (+ − ⤢, molette, glisser), échelle ; légende repliable (bouton en bas à gauche de la carte) ; panneau **Contraintes / Sélection / Météo** ; détail d'une ligne (état, période, transit, risque N-1, « Simuler son ouverture ») ou d'un poste (sous-schéma unifilaire, reprise des postes en antenne) ; **curseur temporel** en bas de la carte (zoom à la molette de l'année au jour, repères des coupures, rouges si des postes sont isolés ; clic pour y aller) |
| **Carte** | **Fonds** (menu Couches) : Plan (défaut, hors ligne, à la manière d'un plan grand public : terre crème, mer bleue, routes principales OpenStreetMap embarquées, noms des communes selon le zoom), OSM, Plan clair et Sombre (OpenStreetMap filtré à l'affichage), Relief (OpenTopoMap), Plan IGN, Satellite (photographies aériennes IGN) ; **découpage administratif** : 360 communes ou 19 intercommunalités (EPCI), noms affichés selon le zoom, zone contenant un poste isolé teintée en rouge ; **recherche** d'une commune (nom ou code INSEE), d'un EPCI ou d'un poste, au clavier (↑ ↓ Entrée) ; **fiche d'une zone** : population, EPCI, postes situés dans la zone et leur état, lignes raccordées ; chaque poste est rattaché à sa commune ; noms des postes placés sans chevauchement |
| Éditer | Interrupteur (consignation virtuelle et projet de réseau) : chaque clic sur une ligne l'ouvre virtuellement ; postes isolés et lignes critiques recalculés, bandeau pour tout refermer |
| Projet de réseau | En simulation, **+ Poste** (clic sur la carte) et **+ Ligne** (clic sur deux postes) ajoutent des éléments **virtuels** (pointillés verts). Le panneau d'un élément le renomme, le déplace, change ses extrémités, le **rend physique** (trait plein, compté aussi hors simulation) ou le supprime (bouton ou touche **Suppr** ; confirmation pour un élément physique). Une ligne physique du projet se consigne comme une ligne du réseau (clic en mode Éditer). Une ligne existante peut être **re-tracée** (« Modifier le tracé ») : elle est alors consignée et remplacée par la ligne du projet. Le bandeau affiche l'effet du projet (« 7 → 3 lignes critiques »). **Projet ▾** exporte, importe ou vide les éléments virtuels. Le projet est gardé dans le navigateur, jamais en base par l'API. |
| Météo du réseau | Météo 2025 embarquée (Open-Meteo, CC BY 4.0) au milieu de chaque ligne : capacité dynamique (selon la température de l'air, avec un vent prudent fixe), alertes rafales et chaleur (moyenne du jour), tendance des jours suivants ; seuils dans `display.meteo`. Panneau ouvert depuis **Couches → Météo du réseau** (ou l’onglet Météo du panneau de droite) : la case « Afficher la météo sur la carte » pose sur chaque ligne son coefficient de capacité et les pictogrammes de risque ; bouton « Prochain jour à risque » |
| **Comparer deux états** | Instants A et B (⇄, +1 j / +1 sem. / +1 mois) et **curseur temporel à deux poignées** A et B sur la même piste, avec les repères des coupures (un clic sur la piste ou un repère y amène la poignée la plus proche) ; synthèse (lignes qui changent, coupées, contraintes, postes isolés de A à B) ; vue **Différence** (une carte colorée par évolution) ou **Côte à côte** (deux cartes au zoom lié) ; tableau des changements et contraintes apparues / levées |
| **Statistiques** | Bilan d'une période (historique 2025 ou prévisionnel 2027) : nombre de coupures, heures avec une ligne coupée ou un poste isolé, coupures simultanées, lignes critiques en moyenne ; **graphique mensuel** ; lignes les plus coupées, postes les plus souvent isolés, lignes critiques le plus longtemps, **déficits de reprise N-2** par semaine. Un **curseur à deux poignées** (le même que celui de la carte : molette pour zoomer, repères des coupures) limite l'étude à une période, début et fin à l'heure près ; « Toute l'année » revient à la période entière. **Exporter** télécharge les données de la période choisie : classeur Excel (une feuille par tableau) en mode API, CSV en mode démo. Un clic sur une ligne ou sur la tuile du maximum ouvre la carte à cet instant. Présentation sobre, en trois blocs : un bandeau de quatre chiffres avec les faits marquants (mois le plus exposé, poste le plus touché, ligne la plus coupée) ; « Dans le temps », au choix **par jour** (calendrier : une case par jour, bleu clair = ligne coupée, bleu foncé = poste isolé, clic = carte ce jour-là) ou **par mois** (heures avec poste isolé emboîtées dans les heures avec coupure) ; « Classements », un tableau à la fois (lignes coupées, postes isolés, lignes critiques, reprise N-2) |
| **Programme de travaux** | Synthèse du prévisionnel 2027 (chantiers, période, lignes, durée cumulée, conflits) ; **planning** de Gantt ou **liste** triable ; **conflits** (deux chantiers simultanés qui isolent ensemble un poste) ; import d'un programme (CSV ou JSON) contrôlé ligne par ligne |
| **Méthode & paramétrage** | Origine des données, calcul des impacts, paramétrage par `config/config.yaml`, limites |
| Exports | Menu Exporter, quatre documents à la charte EDF : **Carte SVG** et **Carte PNG** (planche A4 : bandeau de titre, date et régime, chiffres clés, carte aux noms sans chevauchement, lignes hors tension numérotées, légende, échelle, nord, pied de page) ; **Rapport PDF** et **Rapport Word** (synthèse, carte, tableau des lignes hors tension et de leurs contraintes aux mêmes numéros que la carte, risques N-1, météo). Statistiques : classeur **Excel** (une feuille par tableau, en-têtes figés et filtrables). En mode API, Word et Excel viennent du serveur (`src/exports/`), mis à la même charte |

Raccourcis : ← → une heure, Maj + ← → un jour, espace pour la lecture, + − 0 pour le zoom.

### Fichiers

| Fichier | Rôle |
|---|---|
| `web/index.html`, `web/css/app.css` | Coque (barre latérale, en-tête) et style, thèmes clair et sombre |
| `web/vendor/fonts/` | Polices Inter et Barlow Semi Condensed (licence OFL), servies localement |
| `web/js/app.js` | Thème, chargement, routeur des pages |
| `web/js/pages/` | Les quatre pages : `reseau.js`, `comparer.js`, `programme.js`, `methode.js` |
| `web/js/ui.js` | Barre du temps, légende, menus |
| `web/js/map.js` | Carte interactive (Leaflet) : fonds, découpage, recherche, réseau, cartes liées |
| `web/js/planche.js` | Planche cartographique des exports (SVG, PNG, carte des rapports) |
| `web/js/schema.js` | Ancien schéma vectoriel, gardé pour `exportSvg` de la carte |
| `web/js/corse-routes.js` | Routes principales de Corse pour le plan hors ligne (© les contributeurs d'OpenStreetMap, ODbL), tracés simplifiés |
| `web/js/noms-postes.js` | Copie de `config/noms_postes.csv` pour l'interface |
| `web/js/corse-communes.js` | Communes et EPCI de Corse (geo.api.gouv.fr, IGN Admin Express, Licence Ouverte 2.0), contours simplifiés |
| `web/vendor/leaflet/` | Leaflet 1.9.4 (licence BSD 2 clauses), copié tel quel |
| `web/js/substation.js` | Sous-schémas des postes, capacité de reprise des postes en antenne |
| `web/js/exports.js` | Exports : planche SVG et PNG, rapport PDF et Word, classeur Excel des statistiques |
| `web/js/api.js` | Accès aux données : mode démo ou mode API |
| `web/js/demo-engine.js`, `web/js/demo-data.js` | Réponses du mode démo au format du contrat de l'API ; conflits, repères du curseur, import et météo |
| `web/js/demo-meteo.js`, `web/js/corse-contour.js` | Météo 2025 des lignes (Open-Meteo) et contour de la Corse (Licence ouverte) |
| `web/js/time.js` | Dates et heures |

`tests/web/test_interface.py` vérifie que les fichiers chargés existent, qu'aucune ressource ne vient d'internet, que les données de démo correspondent au jeu anonymisé et que la copie de la configuration d'affichage est à jour.

## Open data

Sources ouvertes copiées dans le dépôt : le prototype ne fait aucun appel réseau.

| Source | Licence | Usage |
|---|---|---|
| [Open Data EDF Corse](https://opendata.edf.fr), « Capacités d'accueil du réseau - Corse » (EDF SEI) | Licence Ouverte 2.0 | Noms officiels des 34 postes sources ; capacité d'accueil, file d'attente HTA et capacité réservée S3REnR dans le panneau d'un poste. |
| [geo.api.gouv.fr](https://geo.api.gouv.fr), contours des communes (IGN, INSEE) | Licence Ouverte 2.0 | Commune de chaque poste, pour vérifier la correspondance des noms. |
| [Open-Meteo](https://open-meteo.com), archive 2025 | CC BY 4.0 | Météo au milieu de chaque ligne. |
| IGN, contour de la Corse (france-geojson) | Licence Ouverte | Fond de carte. |

Rafraîchir les capacités d'accueil : `python scripts/fetch_open_data.py`.

## Paramétrage

Tout le paramétrage est dans `config/config.yaml`, modifiable sans toucher au code. Recharger la page (ou relancer l'API) suffit pour voir le changement.

| Section | Ce qu'elle règle |
|---|---|
| `paths` | Emplacement du classeur réel, du jeu de démo et de la base SQLite. |
| `analysis` | Mois d'hiver (`winter_months`) : choix de la limite de reprise N-2, hiver ou été. Limites de validation du projet de réseau (`project` : nombre de postes et de lignes, zone autorisée). |
| `paths.network_additions` | Projet exporté par l'interface (`data/ajouts_reseau.json`, facultatif) : ses postes et lignes **physiques** sont intégrés à la base par `import_data.py`. |
| `api.allowed_origins` | Adresses de l'interface autorisées à appeler l'API en plus des adresses locales : vide en local, à remplir pour un déploiement sur serveur. |
| `demo` | Génération du jeu de démo : graine aléatoire, motif des noms anonymisés, décimales, alias des postes du classeur (`station_aliases`). |
| `paths.open_data_capacities` | Copie locale de l'open data EDF Corse « Capacités d'accueil du réseau - Corse » (`data/open_data/`), rafraîchie par `python scripts/fetch_open_data.py` (connexion requise, jamais pendant la démo). |
| `paths.station_names` | Fichier `config/noms_postes.csv` (colonnes `poste,nom`) : nom réel affiché pour chaque identifiant `PosteNN`. Un poste absent garde son identifiant. Relu à chaque requête de l'API. Colonne `poste_source` : nom du poste source dans l'open data EDF Corse, pour rattacher sa capacité d'accueil. |
| `display.line_states` | Libellé, couleur et trait (`dash`) de chaque état de ligne : `energized`, `out_of_service`, `degraded`, `virtual_outage`, `virtual_addition` (ligne ajoutée en simulation), `planned_line` (ligne du projet rendue physique), `unknown`. |
| `display.stations`, `display.line_width` | Couleur, rayon et taille du nom des postes ; épaisseur des lignes. |
| `display.n1` | Couleurs et libellés des alertes N-1 (ligne critique, poste isolé). |
| `display.diff` | Couleurs et libellés de la comparaison de deux instants. |
| `display.layers` | Couches proposées dans l'interface, leur ordre et leur visibilité au chargement. |
| `display.units` | Unités affichées (puissance en MW). |
| `display.meteo` | Météo du réseau : température maximale du conducteur, cas de référence, vent prudent retenu pour la capacité dynamique, bornes du facteur, seuils des alertes chaleur (moyenne du jour) et rafales. |

Exemple : pour afficher les lignes consignées en rouge vif, remplacer la couleur de `out_of_service` :

```yaml
display:
  line_states:
    out_of_service:
      color: "#FF0000"
```

Les couleurs s'écrivent au format `#RRGGBB`. La palette par défaut (Okabe-Ito) reste lisible par les daltoniens, et chaque état a son propre trait pour ne pas reposer sur la seule couleur. Une configuration invalide (couleur mal écrite, couche en double, libellé manquant) est signalée au chargement par `load_display()` de `src/config.py`, avec la clé fautive.
