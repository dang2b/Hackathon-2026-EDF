# Scénario de démo

Parcours de 2 min 50 environ, joué sur le jeu de démonstration (`data/demo/`), hors ligne. Les dates ont été choisies parce que plusieurs lignes y sont ouvertes en même temps, qu'elles ont des contraintes à montrer, et qu'elles font apparaître des risques N-1.

Couverture du jeu : historique du 1er janvier au 31 décembre 2025, prévisionnel du 1er janvier au 31 décembre 2027, au pas horaire.

Pour les scénarios d'usage métier (hors démo), voir [`scenarios.md`](scenarios.md).

## Étape 1 : une date historique (≈ 35 s)

- **Date : 9 janvier 2025, 10h00**, mode historique.
- Lignes ouvertes attendues : `Poste16-Poste26`, `Poste16-Poste40`, `Poste21-Poste25_B`.
- À montrer :
  - les trois lignes colorées « consignée », le reste « sous tension », avec la légende ;
  - couches : masquer puis réafficher les noms des postes ;
  - clic sur `Poste16-Poste40` : popup avec ses 3 contraintes (fictives), dont « Production locale à limiter à 39 MW côté Poste40 ».
- Message : « on voit en un coup d'œil ce qui est ouvert, et pourquoi c'est sensible ».

## Étape 2 : bascule vers le prévisionnel (≈ 30 s)

- **Date : 8 mars 2027, 10h00**, mode prévisionnel.
- Lignes ouvertes attendues : `Poste17-Poste20`, `Poste34-Poste37`, `Poste44-Poste28`.
- Message : « le même outil sert à revoir le passé et à préparer les travaux ».

## Étape 3 : risques N-1 et consignation virtuelle (≈ 60 s), le cœur du défi

Toujours le 8 mars 2027, 10h00.

- **Postes déjà sans alimentation** à cause des travaux prévus : `Poste28` (seule ligne : `Poste44-Poste28`), `Poste34` et `Poste46` (coupés par `Poste34-Poste37`). Ils doivent apparaître en alerte.
- **Risques N-1** : la perte d'une seconde ligne couperait d'autres postes. La plus critique : `Poste21-Poste44`, dont la perte isolerait 6 postes (`Poste15`, `Poste17`, `Poste19`, `Poste23`, `Poste37`, `Poste44`).
- **Consignation virtuelle** : consigner `Poste21-Poste44` d'un clic, et voir ces 6 postes passer en alerte.
- Message : « avant de valider une fenêtre de travaux, on sait quels postes on met en danger ».

Ces résultats supposent qu'un poste est « alimenté » s'il reste relié au plus grand ensemble connexe du réseau. À recaler sur la définition retenue dans `src/core` dès qu'elle existe.

## Étape 4 : comparaison de deux états (≈ 30 s)

- **Instant 1 : 5 mars 2027, 10h00** ; **instant 2 : 8 mars 2027, 10h00**, mode prévisionnel.
- Changements attendus :
  - remises sous tension : `Poste16-Poste25_A`, `Poste27-Poste30` ;
  - nouvelles consignations : `Poste17-Poste20`, `Poste34-Poste37` ;
  - inchangée, ouverte aux deux instants : `Poste44-Poste28`.
- Message : « d'une semaine à l'autre, on voit ce qui change ».

## Étape 5 : exports (≈ 15 s)

- Export SVG du schéma affiché, et export Word de la journée du 8 mars 2027 (schéma, lignes ouvertes, alertes N-1, contraintes).
- Message : « le résultat part directement dans un compte rendu ».

## Vérifications avant la présentation

- [ ] Les lignes ouvertes et les postes en alerte ci-dessus sont bien ceux affichés (sinon, corriger ce document ou le calcul).
- [ ] Le parcours complet tient en moins de 3 minutes, sans connexion réseau.
- [ ] Les fichiers SVG et Word s'ouvrent sur la machine de présentation.
- [ ] La vidéo de secours montre exactement ce parcours.

`tests/test_demo_scenario.py` vérifie automatiquement les lignes ouvertes des étapes 1, 2 et 4. Si le jeu de démo est régénéré (`scripts/make_demo.py`) et que ce test échoue, refaire la recherche des dates.
