# Limites du prototype

Ce que le prototype ne fait pas, ou fait de façon simplifiée. Document à compléter jusqu'au gel de 12h le jour 2.

**Prototype pédagogique** (notice EDF) : il ne doit pas guider des manœuvres réelles.

## Données

- **Noms des postes.** Les identifiants restent `PosteNN` ; les noms réels, autorisés par EDF, sont affichés à partir de `config/noms_postes.csv`. 34 postes portent le **nom officiel de leur poste source**, tiré de l'open data EDF Corse (jeu « Capacités d'accueil du réseau - Corse ») : la correspondance avec les identifiants suit l'ordre alphabétique des noms et la commune où se trouve chaque poste, à faire confirmer par EDF. Poste44 et Poste45, absents de l'open data, gardent un nom de commune ou de site. Le poste « LORETO » du classeur, sans coordonnées, est rattaché à `Poste24` (Loreto) par `demo.station_aliases` dans `config/config.yaml` : la ligne `LORETO-Poste34` devient `Poste24-Poste34`. Rattachement à faire confirmer par EDF. Le mode démo sans API affiche toujours les identifiants. Les textes de contraintes sont fictifs.
- **Deux états seulement.** La disponibilité d'une ligne vaut 1 (sous tension) ou 0 (consignée). Les états intermédiaires (dégradé, annotations) ne sont pas présents dans les données : ils ne peuvent être affichés que s'ils sont ajoutés à la source.
- **Périodes couvertes.** Historique et transits : année 2025. Prévisionnel : année 2027. Le mode (historique ou prévisionnel) est choisi d'après la période qui contient la date. Une date hors de ces périodes, par exemple en 2026, est refusée : l'API renvoie une erreur 422 qui indique les périodes couvertes.
- **Pas horaire.** L'état est connu heure par heure.
- **Fuseau horaire non confirmé.** Le jeu contient l'heure `2025-03-30 02:00`, qui n'existe pas en heure de Paris. Les horodatages sont traités tels quels, sans conversion.
- **Pas de transformateurs, disjoncteurs ni jeux de barres.** Le classeur ne les décrit pas. Les sous-schémas des postes et la couche transformateurs restent donc simplifiés, et seules les lignes peuvent être consignées virtuellement (la notice EDF cite aussi les disjoncteurs et les jeux de barres 90 kV).
- **Coordonnées réelles.** Les coordonnées des postes sont celles du classeur EDF. Décision d'équipe : elles sont conservées telles quelles, car EDF les fournit dans un jeu de référence déjà anonymisé.
- **Poste sans coordonnées.** Le classeur cite « LORETO » sans coordonnées : `make_demo.py` le rattache à `Poste24` (`demo.station_aliases`). Un autre poste inconnu recevrait un nouvel identifiant et des coordonnées inventées près de son voisin ; importé directement depuis le classeur réel, il reste sans position.
- **Capacité de reprise manquante.** `Poste29` n'a pas de limite de reprise N-2 (valeur vide dans la source, `NULL` en base).
- **Contraintes inventées.** Les textes de contraintes du classeur sont des textes de remplissage ; le jeu de démo les remplace par des textes générés, marqués « contrainte fictive ».
- **Unités supposées.** Les transits et les consommations sont supposés en MW, en attente de confirmation par EDF.
- **Open data.** Sources ouvertes embarquées, sans appel réseau : capacités d'accueil des postes sources de l'open data EDF Corse (Licence Ouverte 2.0, `data/open_data/`), contours des communes (geo.api.gouv.fr, Licence Ouverte 2.0), météo 2025 d'Open-Meteo (CC BY 4.0) et contour de la Corse de l'IGN (Licence ouverte). La production horaire par filière de l'open data EDF Corse s'arrête à 2024 : elle n'est pas utilisée, l'historique du prototype étant 2025.

## Analyse N-1

- **Analyse topologique.** Un poste est considéré comme alimenté s'il reste relié au reste du réseau par des lignes disponibles. Le prototype ne calcule ni transits, ni reports de charge, ni surcharges : une ligne restée en service est supposée capable de tout reprendre.
- **Renforcement simulé topologique.** Une ligne ou un poste ajouté virtuellement n'a ni longueur, ni capacité, ni coût : le projet montre quels risques il supprimerait, pas s'il est réalisable. Rien n'est enregistré en base par l'API.
- **Projet de réseau gardé dans le navigateur.** Les postes et lignes du projet sont stockés dans le navigateur (localStorage) : changer de navigateur ou vider ses données les efface. Les exporter (Projet ▾) pour les garder ou les partager. Un poste ne peut être posé que sur la terre (contour IGN de la Corse) : en mer, le curseur indique l'interdiction et rien n'est posé. L'API vérifie de son côté la zone du réseau (`analysis.project.bounds` dans `config/config.yaml`) ; si elle refuse un projet (fichier importé, par exemple), le bandeau de la simulation affiche la raison et l'analyse continue sans le projet.
- **Intégration en base partielle.** `import_data.py` intègre les postes et lignes physiques, sans contraintes, transits ni capacité de reprise pour eux ; les modifications de tracé d'une ligne existante ne sont pas intégrées. Le rapport Word ne distingue pas encore une ligne physique d'une ligne virtuelle.
- **Pas de postes sources.** Faute de liste des points d'injection, un poste est « alimenté » s'il appartient au plus grand ensemble connexe du réseau (`src/core/n1.py`).
- **Capacités de reprise.** L'interface affiche, pour un poste en antenne, sa charge de la semaine face à sa limite de reprise N-2 (hiver ou été). Un déficit de reprise est signalé dans la fiche du poste sélectionné et, pour chaque poste menacé, dans le document Word (`src/core/backup.py` : charge de la semaine face à la limite de la saison, mois d'hiver dans `analysis.winter_months`) ; il n'est pas en alerte sur la carte.

## Interface

- **Mode démo.** Sans API, l'interface utilise `web/js/demo-data.js`, extrait fictif du jeu de démo. Ce fichier contient aussi une copie de la section `display` de la configuration : il est à regénérer si la configuration ou le jeu de démo changent (le test `tests/web/test_interface.py` le signale).
- **N-1 en mode démo.** Sans API, l'interface calcule les risques N-1 avec le même principe topologique que `src/core/n1.py` ; en mode API, elle lit la route `/n1`.
- **États spéciaux de démonstration.** Quelques états « dégradé » sont ajoutés aux données de l'interface pour montrer leur affichage ; ils sont absents du jeu de démo.
- **Sous-schémas génériques.** Les postes ne sont pas décrits en détail : un sous-schéma montre un jeu de barres et un départ par ligne raccordée.
- **Document Word du mode démo.** Sans API, il est composé dans le navigateur (format MHTML, ouvert par Word) ; en mode API, c'est celui de `src/exports/word.py` (`/export/word`).
- **Transits.** Seulement en historique (2025, seule année mesurée). En mode API, la couche affiche la valeur de l'heure choisie (`/transits`) ; en mode démo, la moyenne 2025 de la ligne pour le mois et l'heure choisis.
- **Calculs faits par l'interface.** Les conflits de travaux, l'import d'un programme et la météo sont calculés dans le navigateur sur les données de démonstration, y compris en mode API (l'API n'a pas encore de route pour eux). Un programme importé n'est pas enregistré : il remplace celui de démo jusqu'au rechargement de la page.
- **Capacité dynamique prudente.** L'archive ne donne que le vent **maximal** du jour : l'utiliser surestimait le refroidissement (capacité au plafond de +50 % un jour sur deux). Le calcul retient donc un vent prudent fixe (`display.meteo.design_wind_ms`) : seule la température de l'air fait varier la capacité, d'environ +22 % en janvier à +6 % en août. L'alerte chaleur porte sur la température **moyenne** du jour.
- **Pas d'orages dans l'archive météo.** Aucun jour d'orage n'apparaît en 2025 dans l'extrait Open-Meteo (codes météo issus d'une réanalyse, qui ne signale pas les orages) : l'alerte « orage » existe mais ne se déclenche jamais sur ces données.
- **Transits sans sens.** Les transits de `lignes_puissance_histo` sont toujours positifs (0 à 42 MW) : ils donnent l'intensité du flux, pas sa direction.
- **Transits sans report de charge.** Dans le jeu fourni, quand une ligne est coupée, ses voisines ne reprennent pas son transit : le second circuit d'une liaison double garde son niveau habituel (par exemple 18,7 MW contre 21 MW en temps normal pour Poste13-Poste31_B). Les transits servent donc d'illustration, pas à évaluer une surcharge après consignation.
- **Conflits du programme jugés par paire.** Un conflit est une paire de chantiers simultanés qui, sur le réseau complet, isole un poste qu'aucun des deux n'isole seul. Les situations où trois chantiers ou plus sont nécessaires apparaissent dans les repères rouges du curseur temporel et l'analyse N-1 de la date.
- **Météo figée.** La météo est un extrait 2025 embarqué (`web/js/demo-meteo.js`, Open-Meteo) ; il n'y en a pas pour 2027. La capacité dynamique est une formule simplifiée du bilan thermique d'un conducteur, indicative.
- **Temps de réponse en mode API.** Sur un ordinateur portable récent, la page Réseau se met à jour en 2 s environ après un changement de date, la page Comparer en 3 s environ (5 appels à l'API). Pendant la démo, attendre l'affichage avant de commenter.
- **Fonds de carte en ligne.** Le fond par défaut, les communes et les EPCI sont embarqués : la carte fonctionne sans connexion. Les fonds « OSM », « Plan clair », « Sombre », « Relief », « Plan IGN » et « Satellite » chargent des images depuis internet (tile.openstreetmap.org, tile.opentopomap.org, data.geopf.fr) quand l'utilisateur les choisit : c'est la seule exception à la règle « aucune ressource externe ». Sans connexion, un message l'indique et le fond hors ligne reste disponible. Ces services reçoivent la zone regardée (numéros de tuiles), jamais les données du réseau.
- **Usage des fonds.** OpenStreetMap et la Géoplateforme IGN sont gratuits et sans clé pour un usage modéré ; un déploiement à EDF devrait passer par un serveur de tuiles interne.
- **Satellite aux petits zooms.** Les photographies aériennes IGN montrent un cadre autour de la Corse aux zooms les plus larges (limite de la mosaïque) ; il disparaît en zoomant.
- **Communes et EPCI.** Contours simplifiés (environ 30 m), à la date du téléchargement (geo.api.gouv.fr) ; les EPCI sont reconstitués par union de leurs communes. Un poste est rattaché à la commune qui contient ses coordonnées.
- **Noms des postes d'après la commune.** Le nom affiché est celui de la commune qui contient les coordonnées du poste ; il peut différer du nom officiel du poste source (un lieu-dit, par exemple), qui reste dans `config/noms_postes.csv`.
- **Calendrier du tableau de bord.** Il est composé dans l'interface à partir des épisodes de coupure de l'API (`/events`) : un jour est marqué « poste isolé » (bleu foncé) dès qu'un épisode en cours ce jour-là isole un poste, même quelques heures ; le décompte exact en heures reste celui des tuiles et du graphique mensuel (`/dashboard`).
- **Plan hors ligne.** Ses routes sont les routes principales et secondaires d'OpenStreetMap, simplifiées et figées à la date du téléchargement (`web/js/corse-routes.js`) ; les petites routes et le relief n'y figurent pas. Il imite le style d'un plan grand public sans en reprendre les données.
- **Fonds CARTO écartés.** Les plans clair et sombre de CARTO demandent désormais une clé d'accès : ils sont remplacés par le plan OpenStreetMap filtré à l'affichage.
- **Noms des postes.** Un nom qui chevaucherait un autre nom ou un poste n'est pas affiché à ce zoom : il apparaît en zoomant ou au survol du poste.
- **Exports.** La planche et les rapports montrent le réseau sur le contour de la Corse, pas le fond de carte ni le découpage affichés à l'écran. Le rapport PDF passe par la boîte d'impression du navigateur (« Enregistrer au format PDF »). En mode démo, le rapport Word est un fichier `.doc` au format MHTML, que Word ouvre directement, et le classeur Excel est écrit dans le navigateur. En mode API, le Word du serveur garde son propre schéma, plus simple que la planche (sans contour ni échelle).

## Fonctionnement

- **Usage local, mono-utilisateur.** Pas d'authentification ni de gestion des accès concurrents. Le déploiement sur un serveur Linux est décrit dans le README (adresses autorisées dans `api.allowed_origins`), mais n'a pas été testé sur un vrai serveur ; à réserver à un réseau interne de confiance.
- **Données figées.** La base est remplie par un import manuel (`scripts/import_data.py`). Il n'y a pas de synchronisation automatique avec les outils d'EDF.
- **Écran d'ordinateur d'abord.** L'interface est conçue pour un écran de PC. Elle reste utilisable sur téléphone (consultation de la carte, des contraintes, des statistiques), mais l'édition du réseau et le planning des travaux y sont peu confortables.

## Qualité

- **Tests.** Les tests couvrent le calcul, l'API, les exports, le jeu de démo et les fichiers de l'interface (`tests/web/`). Pas de test automatisé de l'interface dans le navigateur.
- **Systèmes testés.** `scripts/check_install.py` a réussi sur les machines de l'équipe sous macOS, Linux et Windows au début du hackathon (J1). Depuis, seule l'installation macOS a été refaite (Python 3.15, avec Pillow) : relancer le script sur Linux et Windows après le gel.
