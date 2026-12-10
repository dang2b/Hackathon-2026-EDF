# Pitch : plan des 6 diapositives

Présentation de 5 minutes, jour 2 à 15h30. La démo en direct prend plus de la moitié du temps. Le fil rouge est le **risque N-1**, cœur du défi selon la notice d'EDF.

| # | Diapositive | Durée | Contenu | Message à faire passer |
|---|---|---|---|---|
| 1 | Le problème | 0:30 | Le réseau HTB corse est très maillé par endroits, en antenne ailleurs. Des travaux toute l'année. Question sans outil aujourd'hui : « si je consigne cette ligne, quels postes risquent la coupure au prochain incident ? » | On répond au cœur du défi : le risque N-1. |
| 2 | Notre réponse | 0:15 | Une phrase : « l'état du réseau HTB à n'importe quelle date, passé ou prévu, et les postes en danger ». Les actions : voir, basculer, simuler, comparer, exporter. | Le produit en une phrase. |
| 3 | Démo en direct | 2:50 | Parcours de `docs/scenario_demo.md` : 9 janvier 2025 (historique), 8 mars 2027 (prévisionnel), l'exemple de la notice EDF rejoué (Loretto/Sagone consignée → risque Castirla/Corscia, 19 juin 2027), comparaison 5 mars / 8 mars 2027, exports. Vidéo de secours prête. | Ça marche, et on retrouve le cas donné par EDF. |
| 4 | Comment c'est construit | 0:25 | Schéma de `docs/architecture.md` : import → SQLite → calcul pur Python → API → interface. Paramétrage par `config/config.yaml`, sans toucher au code. Open data : noms officiels et capacités d'accueil des postes (EDF Corse, Licence Ouverte 2.0), météo Open-Meteo (CC BY 4.0), contour IGN. | C'est maintenable et adaptable par EDF. |
| 5 | Qualité et sécurité | 0:30 | Données réelles hors du dépôt (seuls les noms des postes, autorisés par EDF), jeu de démo vérifié par des tests, 100 % hors ligne, API locale, requêtes SQL paramétrées, testé sur macOS, Linux et Windows. | On peut faire confiance au prototype. |
| 6 | Limites et suite | 0:30 | 2 ou 3 limites honnêtes (`docs/limites.md`, notamment l'analyse N-1 topologique) et la suite : N-1 électrique (reports de charge), capacité de reprise affichée sur le schéma, branchement sur les sources réelles. Déjà faits en bonus, à citer si le temps le permet : animation temporelle, couche des transits, charge des postes en antenne, capacité de reprise des postes menacés chiffrée dans le Word d'une simulation. | On sait où on en est, et où aller. |

Total : 5:00. Si la démo déborde, couper dans la diapositive 4.

## Ordre des critères du jury

Rang 1 = le plus important (cahier des charges). Donner le plus de temps et de place aux critères les mieux classés ; reporter ici leur liste dès qu'on l'a sous les yeux. Les exigences transverses notées par le jury (sécurité, UX, scénarios d'usage, écosystème, open data) doivent toutes être visibles, au moins en une ligne, dans les diapositives 4 à 6.

## Règles pour les slides

- Une idée par diapositive, peu de texte : le détail se dit à l'oral.
- Captures d'écran du prototype sur le jeu de démo, en mode API (noms réels des postes, autorisés par EDF).

## Préparation

- [ ] Captures d'écran prises sur le parcours final, en mode API (J2 après 12h). La capture de la diapositive 3 (Loreto–Sagone simulée le 19 juin 2027, noms officiels) a été refaite le 10/12 à 16h ; la refaire si l'interface change encore.
- [ ] Chiffres des diapositives vérifiés juste avant la présentation : 36 postes, nombre de tests (`python -m pytest`, 120 le 10/12 à 16h15).
- [ ] Une version .pptx des slides existe pour Canva (import « Créer un design » → « Importer un fichier ») : la régénérer si les slides changent.
- [ ] Vidéo de secours enregistrée et copiée sur la machine de présentation et sur une clé USB.
- [ ] Répétition chronométrée : moins de 5:00 deux fois de suite.
- [ ] Démo testée sur la machine de présentation, sans Wi-Fi.
- [ ] Qui parle à quel moment : à définir.
