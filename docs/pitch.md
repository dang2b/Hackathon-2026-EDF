# Pitch : plan des 6 diapositives

Présentation de 5 minutes, jour 2 à 15h30. La démo en direct prend la moitié du temps ; les slides servent à poser le problème et à montrer que le prototype est solide.

| # | Diapositive | Durée | Contenu | Message à faire passer |
|---|---|---|---|---|
| 1 | Le problème | 0:30 | Le réseau HTB corse, des travaux toute l'année, l'état du réseau dispersé entre l'historique et l'export des travaux. Une question qu'on se pose aujourd'hui sans outil : « à telle date, qu'est-ce qui est ouvert, et avec quelles contraintes ? » | On répond à un besoin concret d'exploitation. |
| 2 | Notre réponse | 0:20 | Une phrase : « l'état du réseau HTB à n'importe quelle date et heure, passé ou prévu ». Les 4 actions : voir, basculer, comparer, exporter. | Le produit en une phrase. |
| 3 | Démo en direct | 2:40 | Parcours de `docs/scenario_demo.md` : 9 janvier 2025 (historique), 8 mars 2027 (prévisionnel), comparaison 5 mars / 8 mars 2027, exports SVG et Word. Vidéo de secours prête. | Ça marche, sur un vrai parcours. |
| 4 | Comment c'est construit | 0:30 | Schéma de `docs/architecture.md` : import → SQLite → calcul pur Python → API → interface. Paramétrage par `config/config.yaml`, sans toucher au code. | C'est maintenable et adaptable par EDF. |
| 5 | Qualité et sécurité | 0:30 | Données réelles jamais dans le dépôt, jeu de démo anonymisé et vérifié par des tests, fonctionnement 100 % hors ligne, testé sur macOS, Linux et Windows, nombre de tests. | On peut faire confiance au prototype. |
| 6 | Limites et suite | 0:30 | 2 ou 3 limites honnêtes (`docs/limites.md`) et les prochaines étapes : états dégradés, transits, animation temporelle, branchement sur les sources réelles. | On sait où on en est, et où aller. |

Total : 5:00. Garder 10 à 15 secondes de marge en coupant dans la diapositive 4 si la démo déborde.

## Règles pour les slides

- Une idée par diapositive, peu de texte : le détail se dit à l'oral.
- Captures d'écran du prototype sur le jeu de démo uniquement (noms `PosteNN`).
- Ordre et poids des diapositives 4 à 6 à ajuster selon les critères du jury (voir `docs/questions_ouvertes.md`, question 3).

## Préparation

- [ ] Captures d'écran prises sur le parcours final (J2 après 12h).
- [ ] Vidéo de secours enregistrée et copiée sur la machine de présentation et sur une clé USB.
- [ ] Répétition chronométrée : moins de 5:00 deux fois de suite.
- [ ] Démo testée sur la machine de présentation, sans Wi-Fi.
- [ ] Qui parle à quel moment : à définir.
