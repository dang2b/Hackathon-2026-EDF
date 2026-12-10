# Limites du prototype

Ce que le prototype ne fait pas, ou fait de façon simplifiée. Document à compléter jusqu'au gel de 12h le jour 2.

## Données

- **Données anonymisées.** Les noms de postes et de lignes sont fictifs (`PosteNN`) et les textes de contraintes sont fictifs. Le prototype n'a pas été évalué sur les données réelles en conditions d'exploitation.
- **Deux états seulement.** La disponibilité d'une ligne vaut 1 (sous tension) ou 0 (consignée). Les états intermédiaires (dégradé, annotations) ne sont pas présents dans les données : ils ne peuvent être affichés que s'ils sont ajoutés à la source.
- **Périodes couvertes.** Historique et transits : année 2025. Prévisionnel : année 2027. Le mode est choisi d'après la date : passée, historique ; future, prévisionnel. Une date hors de ces périodes (par exemple en 2026) renvoie le dernier état connu de la source, ou toutes les lignes sous tension, sans avertissement.
- **Pas horaire.** L'état est connu heure par heure.
- **Fuseau horaire non confirmé.** Le jeu contient l'heure `2025-03-30 02:00`, qui n'existe pas en heure de Paris. Les horodatages sont traités tels quels, sans conversion.
- **Pas de transformateurs, disjoncteurs ni jeux de barres.** Le classeur ne les décrit pas. Les sous-schémas des postes et la couche transformateurs restent donc simplifiés.
- **Coordonnées réelles.** Les noms des postes sont anonymisés, mais leurs coordonnées sont celles du classeur EDF : un poste reste repérable sur une carte. Décision d'équipe : elles sont conservées telles quelles, car EDF les fournit dans un jeu de référence déjà anonymisé.
- **Poste sans coordonnées.** Un poste cité par une ligne n'a pas de coordonnées dans le classeur. Le jeu de démo lui en invente, près de son voisin ; avec le classeur réel, il est importé sans position.
- **Capacité de reprise manquante.** `Poste29` n'a pas de limite de reprise N-2 (valeur vide dans la source, `NULL` en base).
- **Contraintes inventées.** Les textes de contraintes du classeur sont des textes de remplissage ; le jeu de démo les remplace par des textes générés, marqués « contrainte fictive ».
- **Unités supposées.** Les transits et les consommations sont supposés en MW, en attente de confirmation par EDF.
- **Open data.** Les données du portail open data Corsica ne sont pas utilisées.

## Analyse N-1

- **Analyse topologique.** Un poste est considéré comme alimenté s'il reste relié au reste du réseau par des lignes disponibles. Le prototype ne calcule ni transits, ni reports de charge, ni surcharges : une ligne restée en service est supposée capable de tout reprendre.
- **Pas de postes sources.** Faute de liste des points d'injection, un poste est « alimenté » s'il appartient au plus grand ensemble connexe du réseau (`src/core/n1.py`).
- **Capacités de reprise.** La comparaison entre la consommation d'un poste isolé et sa limite de reprise N-2 est un bonus, pas garanti dans le prototype.

## Fonctionnement

- **Usage local, mono-utilisateur.** Pas d'authentification ni de gestion des accès concurrents. Le déploiement sur un serveur Linux est une option non réalisée à ce stade.
- **Données figées.** La base est remplie par un import manuel (`scripts/import_data.py`). Il n'y a pas de synchronisation automatique avec les outils d'EDF.
- **Écran d'ordinateur.** L'interface est conçue pour un écran de PC, pas pour un mobile.

## Qualité

- **Tests.** Les tests couvrent le calcul, l'API, les exports et le jeu de démo. Pas de test automatisé de l'interface dans le navigateur.
- **Systèmes testés.** À compléter avec les résultats de `scripts/check_install.py` sur les machines de l'équipe (macOS, Linux, Windows).
