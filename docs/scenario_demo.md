# Scénario de démo

Parcours de 3 minutes environ, joué sur le jeu de démonstration (`data/demo/`), hors ligne. Les dates ont été choisies parce que plusieurs lignes y sont ouvertes en même temps et qu'elles ont des contraintes à montrer.

Couverture du jeu : historique du 1er janvier au 31 décembre 2025, prévisionnel du 1er janvier au 31 décembre 2027, au pas horaire.

## Étape 1 : une date historique (≈ 45 s)

- **Date : 9 janvier 2025, 10h00**, mode historique.
- Lignes ouvertes attendues : `Poste16-Poste26`, `Poste16-Poste40`, `Poste21-Poste25_B`.
- À montrer :
  - les trois lignes colorées « consignée », le reste « sous tension » ;
  - couches : masquer puis réafficher les noms des postes ;
  - clic sur `Poste16-Poste40` : popup avec ses 3 contraintes (fictives), dont « Production locale à limiter à 39 MW côté Poste40 », et le sous-schéma du poste.
- Message : « on voit en un coup d'œil ce qui est ouvert, et pourquoi c'est sensible ».

## Étape 2 : bascule vers le prévisionnel (≈ 45 s)

- **Date : 8 mars 2027, 10h00**, mode prévisionnel (export des travaux).
- Lignes ouvertes attendues : `Poste17-Poste20`, `Poste34-Poste37`, `Poste44-Poste28`.
- À montrer : la même vue, alimentée par le fichier des travaux au lieu de l'historique.
- Message : « le même outil sert à revoir le passé et à préparer les travaux ».

## Étape 3 : comparaison de deux états (≈ 45 s)

- **Instant 1 : 5 mars 2027, 10h00** ; **instant 2 : 8 mars 2027, 10h00**, mode prévisionnel.
- Changements attendus :
  - remises sous tension : `Poste16-Poste25_A`, `Poste27-Poste30` ;
  - nouvelles consignations : `Poste17-Poste20`, `Poste34-Poste37` ;
  - inchangée, ouverte aux deux instants : `Poste44-Poste28`.
- Message : « d'une semaine à l'autre, on voit ce qui change ».

## Étape 4 : exports (≈ 30 s)

- Export SVG du schéma affiché, ouvert dans le navigateur.
- Export Word de la journée du 8 mars 2027 : schéma, lignes ouvertes, contraintes.
- Message : « le résultat part directement dans un compte rendu ».

## Vérifications avant la présentation

- [ ] Les lignes ouvertes attendues ci-dessus sont bien celles affichées (sinon, corriger ce document ou le calcul).
- [ ] Le parcours complet tient en moins de 3 minutes, sans connexion réseau.
- [ ] Les fichiers SVG et Word s'ouvrent sur la machine de présentation.
- [ ] La vidéo de secours montre exactement ce parcours.

Si le jeu de démo est régénéré (`scripts/make_demo.py`), refaire la recherche des dates : les lignes ouvertes peuvent changer.
