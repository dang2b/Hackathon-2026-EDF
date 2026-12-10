# AGENTS.md : Visualisation dynamique et temporelle du réseau HTB Corse

Ce fichier guide les agents de code (et les humains) qui travaillent sur ce dépôt. Il décrit le but du projet, le périmètre, l'architecture, le plan d'attaque et les règles à respecter.

## 1. Objectif

Prototype d'application web qui affiche l'état du réseau Très Haute Tension (HTB) corse à une date et une heure données :

- afficher le réseau à un instant t, avec les lignes colorées selon leur état ;
- basculer entre situations historiques (base de données) et prévisionnelles (fichier d'export des travaux) ;
- comparer deux états du réseau ;
- afficher les contraintes d'une ligne ouverte (popups et sous-schémas des postes) ;
- consigner virtuellement une ligne et détecter les risques N-1 : les postes qui perdraient leur alimentation si un second ouvrage tombait ;
- exporter le schéma en SVG et générer un document Word de la journée.

La notice détaillée d'EDF fait du **risque N-1** le cœur du défi : consigner une ligne, simuler la perte d'un second ouvrage, signaler les postes qui perdraient leur alimentation.

Contexte : hackathon EDF, une journée et demie. Présentation de 5 minutes le jour 2 à 15h30. Le livrable est un dépôt Git, une démo locale et des slides.

## 2. Contraintes non négociables

- **Données réelles hors du dépôt, sauf les noms de postes autorisés.** Contraintes inventées. Le classeur, les documents EDF et toute autre donnée réelle ne sont jamais committés, même temporairement. Exception autorisée par EDF (10/12/2026) : les noms réels des postes, dans `config/noms_postes.csv`. Les identifiants `PosteNN` restent les clés du code et de la base.
- **Paramétrage sans modification du code.** Les couches, les seuils, les couleurs d'état et les chemins de données passent par un fichier de configuration.
- **Fonctionnement hors ligne.** Pas d'appel réseau au lancement ni pendant la démo. Les bibliothèques JavaScript sont vendues dans le dépôt.
- **Exécution sur machines personnelles, Linux, Windows et macOS.** Le code doit tourner sur les trois sans adaptation. Versions Python figées dans `requirements.txt`.
- **Format écran PC.** Pas d'application mobile. Un affichage responsive reste souhaitable mais secondaire.
- **Démo de 5 minutes.** Tout ce qui n'est pas dans le parcours de démo est secondaire.

## 3. Périmètre

**Indispensable**
1. Affichage du réseau à une date et une heure choisies.
2. Lignes colorées selon leur état : sous tension, consignée pour travaux, état spécial (dégradé, annotations).
3. Couches activables : lignes, postes et noms, transformateurs.
4. Bascule entre historique et prévisionnel.
5. Comparaison de deux états : ce qui change entre les deux.
6. Popups des contraintes pour une ligne ouverte, avec sous-schémas des postes.
7. Export du schéma en SVG, et document Word de la journée.
8. Paramétrage par fichier de configuration.
9. Consignation virtuelle d'une ou plusieurs lignes, et détection des risques N-1 : postes qui perdraient leur alimentation après la perte d'un second ouvrage, avec alertes sur le schéma.

**Bonus, seulement après le périmètre indispensable validé**
- Animation temporelle (curseur qui fait défiler les travaux jour par jour).
- Détail d'une ligne au clic, au-delà des popups des lignes ouvertes.
- Contexte météo à la date choisie (en cache, sans appel réseau pendant la démo).
- Couche transits (feuille `lignes_puissance_histo`, année 2025).
- Capacités de reprise : comparer la consommation d'un poste isolé, pour la semaine de la date choisie, à sa limite de reprise N-2 (hiver ou été), et signaler le déficit.

**Exigences transverses (notées par le jury, à couvrir dans le périmètre indispensable)**
- **Sécurité** : aucune donnée réelle ni identifiant en dur dans le code. L'API écoute sur `127.0.0.1` par défaut. Dates et identifiants de lignes validés côté serveur. Requêtes SQL paramétrées, jamais construites par concaténation.
- **UX** : écran PC lisible, légende des couleurs d'état visible, unités affichées, sélecteur date et heure utilisable au clavier. Couleurs et libellés lus depuis `config/`.
- **Scénarios d'usage** : au moins deux scénarios décrits dans `docs/scenarios.md` (par exemple : préparer une fenêtre de travaux, comparer un état avant et après des travaux).
- **Écosystème** : `docs/ecosysteme.md` décrit les briques utilisées (Python, FastAPI, SQLite, pandas, python-docx, bibliothèque SVG ou Leaflet), leurs versions et les formats d'entrée et de sortie.
- **Open data** : si les données du portail open data Corsica sont utilisées, indiquer la source et la licence dans le README. Sinon, le noter dans `docs/limites.md`.

**Bonus, seulement après le périmètre indispensable validé**
- Déploiement sur un serveur Linux. Le sujet l'accepte comme option : il ne doit pas gêner l'exécution locale.

**Hors périmètre**
- Authentification, modèle prédictif, application mobile.

## 4. Données

EDF fournit un classeur Excel de référence (`reseau_et_contraintes_reference.xlsx`), à placer dans `data/raw/`. Il contient huit feuilles :

| Feuille | Contenu |
|---|---|
| `postes` | 36 postes, avec latitude et longitude |
| `lignes` | 48 lignes nommées `PosteA-PosteB`, suffixe `_A`/`_B` pour les circuits distincts |
| `lignes_dispo_histo` | disponibilité horaire 2025 (1 sous tension, 0 indisponible), une colonne par ligne |
| `lignes_dispo_prev` | disponibilité horaire prévisionnelle 2027, même format |
| `evenements_prev` | 66 travaux prévus en 2027 (ligne, début, fin, durée) |
| `lignes_puissance_histo` | transits horaires 2025, une colonne par ligne |
| `contraintes_texte` | 1 à 4 contraintes textuelles par ligne (textes de remplissage) |
| `contrainte_postes_antenne` | consommation hebdomadaire de 28 postes et limites de reprise N-2 hiver et été ; noms des postes sur la 4e ligne |

Points d'attention :
- Un poste du classeur, « LORETO », n'a ni identifiant `PosteNN` ni coordonnées : c'est le poste Loreto, `Poste24`. `scripts/make_demo.py` le rattache à `Poste24` via `demo.station_aliases` (`config/config.yaml`), sans créer de poste. Rattachement à faire confirmer par EDF.
- Noms réels des postes : autorisés par EDF (10/12/2026). `config/noms_postes.csv` (colonnes `poste,nom`) associe chaque identifiant `PosteNN` à son nom affiché ; un poste absent garde son identifiant. Le classeur ne donne pas cette correspondance : 34 noms viennent de l'open data EDF Corse (« Capacités d'accueil du réseau - Corse », colonne `poste_source`), rapprochés par ordre alphabétique et par commune ; Poste44 et Poste45 gardent un nom de commune ou de site ; « LORETO » du classeur est rattaché à `Poste24` (Loreto). À faire confirmer par EDF.
- Le classeur ne décrit ni transformateurs, ni disjoncteurs, ni jeux de barres.
- Les coordonnées des postes sont réelles. Décision d'équipe : elles ne sont pas brouillées (jeu de référence fourni par EDF déjà anonymisé).

Le classeur et les documents EDF restent hors du dépôt. Seul le jeu anonymisé de `data/demo/` (un CSV par feuille, même structure) est versionné.

## 5. Architecture

Flux de données :

1. Import (Python, pandas) : classeur de référence ou jeu de démo, lus par `scripts/import_data.py`.
2. Stockage (SQLite, schéma dans `src/db/schema.sql`) : postes, lignes, disponibilité horaire (historique et prévisionnelle), transits, travaux, contraintes, consommation et limites de reprise des postes.
3. Calcul (module logique, sans dépendance à l'interface) :
   - état d'une ligne à l'instant t ;
   - différence entre deux instants ;
   - contraintes des lignes ouvertes ;
   - analyse N-1 sur le graphe du réseau : postes encore alimentés après une ou deux pertes d'ouvrage.
4. API (FastAPI) : expose les calculs en JSON.
5. Interface web : schéma du réseau en SVG, couches, popups, sélecteur date et heure, vue de comparaison.
6. Exports : SVG (depuis le schéma affiché) et document Word (python-docx).

Principe : la logique de calcul ne dépend ni de FastAPI ni du navigateur. Elle doit être testable seule.

Arborescence cible :

```
README.md
AGENTS.md
requirements.txt
config/            # paramétrage (couches, couleurs, chemins), modifiable sans code
data/
  demo/            # jeu de démonstration anonymisé, versionné
  raw/             # données réelles, JAMAIS committées (ignoré par .gitignore)
scripts/
  check_install.py # vérification de l'installation
  create_db.py     # création de la base
  import_data.py   # import historique + fichier d'export
  make_demo.py     # génération du jeu anonymisé
src/
  config.py        # lecture de config/config.yaml
  db/              # schéma SQLite et connexion
  core/            # calcul d'état, diff, contraintes, N-1 (pur Python)
  api/             # FastAPI
  exports/         # SVG et Word
web/
  index.html
  js/              # interface
  vendor/          # Leaflet ou équivalent, copié localement
tests/
docs/
  architecture.md  # schéma d'architecture
  limites.md       # liste claire des limites du prototype
  scenarios.md     # scénarios d'usage
  ecosysteme.md    # briques, versions, formats
  repartition.md   # répartition des tâches entre les 4 rôles
```

## 6. Plan d'attaque

Chaque phase a un critère de sortie. On ne passe à la suivante que si le critère est atteint, sinon on réduit le périmètre.

**Phase 0 : mise en place (9h – 10h jour 1)**
- Créer le dépôt, `.gitignore` (dont `data/raw/`), README minimal, `requirements.txt`.
- Installer l'environnement sur chaque machine, lancer un test vide.
- Sortie : chacun lance `python -m pytest` sans erreur.

**Phase 1 : données et calcul (10h – 18h jour 1)**
- Schéma de la base, création via `scripts/create_db.py`.
- Jeu de démo anonymisé via `scripts/make_demo.py`.
- Import via `scripts/import_data.py`, qui lit le classeur ou le jeu de démo (même structure). Un adaptateur isole le format source, pour absorber un futur changement de format.
- Fonction « état de chaque ligne à t » dans `src/core`, avec tests.
- Analyse N-1 sur le graphe des lignes disponibles, avec tests.
- Sortie : état à t et postes à risque N-1 calculés et testés sur le jeu de démo.

**Phase 2 : interface de base (14h – 19h jour 1)**
- API : route « état du réseau à t ».
- Schéma SVG avec lignes colorées, sélecteur date et heure.
- Sortie (point d'étape 18h) : choisir une date, voir l'état du réseau. Si ce n'est pas le cas, couper le bonus.

**Phase 3 : fonctionnalités indispensables (19h jour 1 – 12h jour 2)**
- Couches activables, bascule historique/prévisionnel.
- Comparaison de deux états.
- Popups et sous-schémas des lignes ouvertes.
- Consignation virtuelle et alertes N-1 sur le schéma.
- Export SVG, puis export Word.
- Scripts de paramétrage et d'import documentés.
- Sortie : les 9 points du périmètre indispensable fonctionnent sur le jeu de démo.

**Phase 4 : gel et finitions (12h – 14h30 jour 2)**
- Gel des fonctionnalités à 12h. Seules les corrections sont acceptées après.
- README, `docs/architecture.md`, `docs/limites.md`, `docs/scenarios.md`, `docs/ecosysteme.md`.
- Vérification des exigences transverses : sécurité (aucune donnée réelle, aucun identifiant en dur), UX (légende, unités), open data (source et licence).
- Vidéo de démo de secours enregistrée.
- Sortie : un clone propre du dépôt, installé et lancé en suivant le README, fonctionne.

**Phase 5 : présentation (14h30 – 15h30 jour 2)**
- Répétition du pitch chronométrée (5 minutes).
- Test de la démo sur la machine de présentation.
- Sortie : démo et slides prêtes, vidéo de secours accessible.

## 7. Conventions de travail

- Gitflow : chaque tâche sur une branche `feat/<nom>` créée depuis `dev`, mergée dans `dev`. `dev` est mergée dans `main` aux jalons stables (point d'étape de 18h, gel de 12h). Pas de commit direct sur `main`.
- Avant de créer une branche ou de committer : `git pull` sur `dev`, pour récupérer le dernier `.gitignore`.
- Commits petits, messages en français, à l'impératif (« Ajoute le calcul de l'état à t »).
- Avant chaque commit : tests passent, pas de donnée réelle dans le diff, pas de dépendance réseau ajoutée.
- Toute nouvelle dépendance Python est ajoutée à `requirements.txt` avec sa version figée.
- Toute bibliothèque JavaScript est copiée dans `web/vendor/`, jamais chargée depuis un CDN.
- Noms de code en anglais (fonctions, variables, fichiers), textes d'interface et documentation en français.
- Pas de logique métier dans l'interface ni dans l'API : elles appellent `src/core`.
- Paramètres (couleurs d'état, couches, chemins, seuils) lus depuis `config/`, jamais en dur.

## 8. Tests

- `tests/core/` : état à t sur des cas limites (ligne sans historique, travaux qui se chevauchent, changement d'heure, données manquantes).
- `tests/api/` : réponses JSON de la route principale.
- `tests/exports/` : le SVG contient les lignes attendues, le document Word s'ouvre.
- Un test de bout en bout lance le parcours de démo et vérifie les sorties.

## 9. Définition de « terminé »

Une fonctionnalité est terminée quand :
- elle est accessible depuis l'interface sans ligne de commande ;
- elle fonctionne sur le jeu de démo, hors ligne ;
- elle a au moins un test ;
- elle est décrite dans le README ou dans `docs/`.

## 10. Ce que l'agent ne doit pas faire

- Committer des données réelles, même pour tester. Utiliser `data/raw/` localement, ignoré par Git. Les documents EDF (`.docx`, `.xlsx`, images) restent eux aussi hors du dépôt.
- Ajouter une dépendance réseau au lancement ou pendant la démo.
- Modifier le format du jeu de démo sans mettre à jour les scripts qui le produisent.
- Réécrire un module entier sans demander, surtout pendant la phase de gel.
- Ajouter une fonctionnalité du bonus avant que le périmètre indispensable soit validé.

## 11. Questions

**Tranchées**

- Format des données : un classeur Excel de huit feuilles, décrit en section 4.
- Postes et noms : feuille `postes`, avec coordonnées. Aucune donnée de transformateur n'est fournie : la couche transformateurs reste à construire ou à décrire dans `docs/limites.md`.
- Couche transits : possible, à partir de `lignes_puissance_histo` (2025 seulement).
- Classement du jury : rang 1 = le plus important (« de 1 (le plus important) à 10 », selon le cahier des charges).
- Coordonnées des postes : conservées telles quelles, sans bruit aléatoire.
- Noms réels des postes : autorisés par EDF (10/12/2026), affichés depuis `config/noms_postes.csv` ; identifiants `PosteNN` inchangés.
- Nom des branches : `feat/<nom>`.
- Vue : les coordonnées étant fournies, une carte géographique est possible, sans tuiles de fond (hors ligne).

**Ouvertes**

À trancher avec l'équipe, à mettre à jour dès réponse :

- Modèle imposé pour le document Word.
- Unités des transits et des consommations (MW supposés, à confirmer avec EDF).
- Données du portail open data Corsica : non trouvées pour le réseau HTB. L'open data EDF Corse (opendata.edf.fr, Licence Ouverte 2.0) est utilisé pour les noms et capacités d'accueil des postes.
