# Questions ouvertes

Questions à poser aux organisateurs ou à trancher dans l'équipe. Mettre à jour la colonne « Réponse » dès qu'on a l'information, puis reporter la décision dans `AGENTS.md` (section 10).

## À poser aux organisateurs

| # | Question | Pourquoi c'est important | Qui est bloqué | Réponse |
|---|---|---|---|---|
| 1 | Le document Word doit-il suivre un modèle imposé (logo, rubriques, mise en page) ? | Sinon on choisit notre propre structure pour `src/exports/word.py`. | Logique (J2 matin) | |
| 2 | Existe-t-il des données de transits exploitables en prévisionnel, ou seulement l'historique (`lignes_puissance_histo`) ? | Décide si la couche transits reste dans le périmètre bonus. | Données, Interface | |
| 3 | Dans le classement des critères du jury, le rang 1 est-il le plus valorisé ? | Fixe l'ordre de priorité des fonctionnalités et le temps donné à chaque partie du pitch. | Tous | |
| 4 | Peut-on utiliser l'open data Corsica (fond de carte, tracés) ? Si oui, en copie locale ? | Carte géographique ou schéma SVG seul. La démo doit tourner hors ligne. | Interface | |
| 5 | Les horodatages sont-ils en heure locale, en UTC, ou en heure d'hiver fixe ? | Le jeu contient `2025-03-30 02:00`, heure qui n'existe pas à Paris (passage à l'heure d'été). Le schéma de la base indique « heure locale ». | Logique | |
| 6 | Que représente un « état spécial » (dégradé, annotation) dans les données ? | La disponibilité ne vaut que 0 ou 1 : on ne peut pas afficher un état dégradé sans une autre source. | Logique, Interface | |
| 7 | L'historique couvre 2025 et le prévisionnel 2027 : faut-il gérer 2026 ? | Une date de 2026 ne renvoie aujourd'hui aucune donnée. | Logique | |
| 8 | Où trouver les transformateurs (liste par poste, puissance) ? | La couche transformateurs est dans le périmètre indispensable, mais aucune feuille ne les décrit. | Données, Interface | |
| 9 | Quelle machine sert à la présentation (OS, Python, Docker, sortie vidéo) ? | Il faut y tester la démo avant 15h30. | Pitch | |

## À trancher dans l'équipe

| # | Question | Proposition | Décision |
|---|---|---|---|
| A | Docker en méthode d'installation principale ou optionnelle ? | Principale seulement si les 4 machines ont déjà Docker. | |
| B | Schéma SVG avec coordonnées géographiques projetées, ou disposition manuelle ? | Projection simple des latitudes et longitudes de `postes.csv`. | |
| C | Comment interpréter une ligne sans contrainte textuelle ? | Popup « aucune contrainte recensée ». | |
