# Limites du prototype

Ce que le prototype ne fait pas, ou fait de façon simplifiée. Document à compléter jusqu'au gel de 12h le jour 2.

## Données

- **Données anonymisées.** Les noms de postes et de lignes sont fictifs (`PosteNN`), les coordonnées de certains postes sont inventées, les textes de contraintes sont fictifs. Le prototype n'a pas été évalué sur les données réelles en conditions d'exploitation.
- **Deux états seulement.** La disponibilité d'une ligne vaut 1 (sous tension) ou 0 (consignée). Les états intermédiaires (dégradé, annotations) ne sont pas présents dans les données : ils ne peuvent être affichés que s'ils sont ajoutés à la source.
- **Périodes couvertes.** Historique : année 2025. Prévisionnel : année 2027. Une date hors de ces périodes ne renvoie aucun état.
- **Pas horaire.** L'état est connu heure par heure. Une consignation qui commence à 8h30 apparaît à 9h ou à 8h selon la source.
- **Fuseau horaire non confirmé.** Le jeu contient l'heure `2025-03-30 02:00`, qui n'existe pas en heure de Paris. Les horodatages sont traités tels quels, sans conversion.
- **Transformateurs.** Aucune source ne décrit les transformateurs des postes : la couche correspondante dépend des données qui seront fournies.

## Fonctionnement

- **Usage local, mono-utilisateur.** Pas d'authentification, pas de déploiement en ligne, pas de gestion des accès concurrents.
- **Données figées.** La base est remplie par un import manuel (`scripts/import_data.py`). Il n'y a pas de synchronisation automatique avec les outils d'EDF.
- **Pas de calcul électrique.** Le prototype affiche les états et les contraintes saisies. Il ne calcule ni transits, ni reports de charge, ni contraintes N-1.
- **Écran d'ordinateur.** L'interface est conçue pour un écran de PC, pas pour un mobile.

## Qualité

- **Tests.** Les tests couvrent le calcul, l'API, les exports et le jeu de démo. Pas de test automatisé de l'interface dans le navigateur.
- **Systèmes testés.** À compléter avec les résultats de `scripts/check_install.py` sur les machines de l'équipe (macOS, Linux, Windows).
