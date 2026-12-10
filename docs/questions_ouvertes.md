# Questions ouvertes

Questions à poser aux organisateurs ou à trancher dans l'équipe. Mettre à jour la colonne « Réponse » dès qu'on a l'information, puis reporter la décision dans `AGENTS.md` (section 11).

## Déjà tranchées (voir `AGENTS.md`, section 11)

- Format des données : classeur Excel de 8 feuilles.
- Transits : couche possible à partir de `lignes_puissance_histo` (2025 seulement), en bonus.
- Classement du jury : rang 1 = le plus important.
- Vue : carte géographique possible avec les coordonnées des postes, sans tuiles de fond.
- Transformateurs : aucune donnée fournie. La couche est à construire autrement ou à décrire dans `docs/limites.md`.

## À poser aux organisateurs

| # | Question | Pourquoi c'est important | Qui est bloqué | Réponse |
|---|---|---|---|---|
| 1 | Le document Word doit-il suivre un modèle imposé (logo, rubriques, mise en page) ? | Sinon on choisit notre propre structure pour `src/exports/word.py`. | Logique (J2 matin) | |
| 2 | Unités des transits et des consommations : MW ? | Les unités doivent être affichées (exigence UX). | Interface, Logique | |
| 3 | Comment définir un poste « alimenté » pour le N-1 : relié au plus grand ensemble du réseau, ou à des postes sources précis ? | Change la liste des postes en alerte. Sans postes sources, on prend le plus grand ensemble connexe. | Logique | Choix provisoire de l'équipe : plus grand ensemble connexe (`src/core/n1.py`). À confirmer avec EDF. |
| 4 | Peut-on utiliser l'open data Corsica ? Quelle licence ? | Source et licence à citer dans le README, sinon à noter dans `docs/limites.md`. | Interface, Pitch | Portail Corsica sans donnée HTB trouvée ; open data EDF Corse (Licence Ouverte 2.0) utilisé pour les noms et capacités d'accueil des postes, cité dans le README. |
| 5 | Les horodatages sont-ils en heure locale, en UTC, ou en heure d'hiver fixe ? | Le jeu contient `2025-03-30 02:00`, heure qui n'existe pas à Paris. Le schéma de la base indique « heure locale ». | Logique | |
| 6 | Que représente un « état spécial » (dégradé, annotation) dans les données ? | La disponibilité ne vaut que 0 ou 1. | Logique, Interface | |
| 7 | L'historique couvre 2025 et le prévisionnel 2027 : faut-il gérer 2026 ? | Une date de 2026 n'a aucune donnée. | Logique | Choix de l'équipe : la date est refusée (erreur 422 avec les périodes couvertes). |
| 8 | Quelle machine sert à la présentation (OS, Python, Docker, sortie vidéo) ? | Il faut y tester la démo avant 15h30. | Pitch | |
| 9 | Le poste « LORETO » du classeur (ligne `LORETO-Poste34`, sans coordonnées) est-il bien Loreto, `Poste24` ? | Sinon un poste en antenne fictif crée de fausses alertes N-1. | Données | Rattaché à `Poste24` (`demo.station_aliases`). L'exemple de la notice (Loretto/Sagone puis Castirla/Corscia) est retrouvé par le calcul. À confirmer par EDF. |
| 10 | La correspondance `PosteNN` → nom officiel (ordre alphabétique et commune) est-elle juste ? | Les noms affichés en dépendent. | Données | 34 postes rapprochés de l'open data EDF Corse. À confirmer par EDF. |

## À trancher dans l'équipe

| # | Question | Proposition | Décision |
|---|---|---|---|
| A | Les coordonnées des postes sont réelles et sont dans `data/demo/postes.csv`, déjà committé. Les bruiter ? | Oui : ajouter un bruit aléatoire dans `scripts/make_demo.py` et régénérer le jeu, pour respecter « données anonymisées uniquement ». | **Non** : coordonnées conservées, le jeu de référence EDF étant déjà anonymisé. |
| B | Docker en méthode d'installation principale ou optionnelle ? | Principale seulement si les 4 machines ont déjà Docker. | |
| C | Nom des branches : `feat/<nom>` (AGENTS.md) ou `Feat-<nom>` (branches déjà créées) ? | Suivre AGENTS.md : `feat/<nom>`. | **`feat/<nom>`**. `Feat-` était une erreur ponctuelle. |
| D | Comment afficher une ligne sans contrainte textuelle ? | Popup « aucune contrainte recensée ». | |
