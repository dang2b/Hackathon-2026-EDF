# Scénario de démo

Parcours de 2 min 50 environ, joué sur le jeu de démonstration (`data/demo/`), hors ligne. Les dates ont été choisies parce que plusieurs lignes y sont ouvertes en même temps, qu'elles ont des contraintes à montrer, et qu'elles font apparaître des risques N-1.

Couverture du jeu : historique du 1er janvier au 31 décembre 2025, prévisionnel du 1er janvier au 31 décembre 2027, au pas horaire.

Pour les scénarios d'usage métier (hors démo), voir [`scenarios.md`](scenarios.md).

## Préparer la démo

Jouer la démo en **mode API** : c'est lui qui utilise le calcul de `src/core` et le document Word de `src/exports`.

```bash
python scripts/create_db.py && python scripts/import_data.py   # une fois
python -m uvicorn src.api.app:app                               # terminal 1
python -m http.server 5500 --bind 127.0.0.1 -d web              # terminal 2
```

Puis ouvrir `http://127.0.0.1:5500/?api=http://127.0.0.1:8000`. En mode API, chaque changement de date met 2 à 3 s à s'afficher : attendre avant de commenter. En bas du menu de gauche, le voyant doit afficher « Mode API ».

**Plan B, sans serveur** : ouvrir `web/index.html` par double-clic (« Mode démo · données fictives »). Mêmes résultats aux étapes 1 à 3. À l'étape 4, le mode démo montre en plus une ligne à l'état spécial (`Poste16-Poste25_B`, dégradé le 5 mars) : 5 changements au lieu de 4. L'export Word est alors composé par le navigateur.

## Étape 1 : une date historique (≈ 35 s)

- **Date : 9 janvier 2025, 10h00**, page « Réseau à l'instant » : saisir la date dans la barre du temps. L'étiquette passe à « Historique ».
- Lignes ouvertes attendues : `Poste16-Poste26`, `Poste16-Poste40`, `Poste21-Poste25_B`.
- À montrer :
  - les trois lignes colorées « consignée » (compteur « 3 coupées »), le reste « sous tension », avec la « Légende » ;
  - « Couches » : masquer puis réafficher les noms des postes ;
  - clic sur `Poste16-Poste40` : onglet « Sélection » avec ses 3 contraintes (fictives), dont « Production locale à limiter à 39 MW côté Poste40 ».
- Message : « on voit en un coup d'œil ce qui est ouvert, et pourquoi c'est sensible ».

## Étape 2 : bascule vers le prévisionnel (≈ 30 s)

- **Date : 8 mars 2027, 10h00** : saisir la date (ou cliquer « Prévisionnel 2027 »). L'étiquette passe à « Prévisionnel ».
- Lignes ouvertes attendues : `Poste17-Poste20`, `Poste34-Poste37`, `Poste44-Poste28`.
- Message : « le même outil sert à revoir le passé et à préparer les travaux ».

## Étape 3 : risques N-1 et consignation virtuelle (≈ 60 s), le cœur du défi

Toujours le 8 mars 2027, 10h00. Onglet « Contraintes » du panneau de droite : les postes isolés en rouge, les lignes critiques en jaune. Compteurs : « 1 poste isolé », « 10 contraintes ».

- **Poste déjà sans alimentation** à cause des travaux prévus : `Poste28` (seule ligne : `Poste44-Poste28`). Il doit apparaître en alerte. En mode API, il s'affiche sous son nom : **Oletta** (`config/noms_postes.csv`). `Poste34` (Sagone) reste alimenté malgré `Poste34-Poste37` : il est aussi relié à Loreto (`Poste24-Poste34`).
- **Risques N-1** : la perte d'une seconde ligne couperait d'autres postes. La plus critique : `Poste21-Poste44`, dont la perte isolerait 6 postes (`Poste15`, `Poste17`, `Poste19`, `Poste23`, `Poste37`, `Poste44`, affichés en mode API : Calvi, Castirla, Corscia, Ile rousse, Sovenzia, Olmeta-di-Tuda).
- **Consignation virtuelle** : activer l'interrupteur « Simulation », cliquer sur `Poste21-Poste44`, et voir ces 6 postes passer en alerte. « Tout refermer » remet le réseau dans son état prévu.
- Message : « avant de valider une fenêtre de travaux, on sait quels postes on met en danger ».

Ces résultats supposent qu'un poste est « alimenté » s'il reste relié au plus grand ensemble connexe du réseau, comme le calcule `src/core/n1.py` (route `/n1`).

## Étape 4 : comparaison de deux états (≈ 30 s)

- Page « Comparer deux états » : **A = 5 mars 2027, 10h00** ; **B = 8 mars 2027, 10h00**. La synthèse doit afficher « Lignes qui changent : 4 » et « Postes isolés : 1 → 1 ».
- Changements attendus :
  - remises sous tension : `Poste16-Poste25_A`, `Poste27-Poste30` ;
  - nouvelles consignations : `Poste17-Poste20`, `Poste34-Poste37` ;
  - inchangée, ouverte aux deux instants : `Poste44-Poste28`.
- Message : « d'une semaine à l'autre, on voit ce qui change ».

## Étape 5 : exports (≈ 15 s)

- Revenir sur « Réseau à l'instant », 8 mars 2027 : menu « Exporter » → Word (schéma, contraintes, sous-schémas), puis SVG. PDF et PNG sont aussi proposés.
- Message : « le résultat part directement dans un compte rendu ».

## Vérifications avant la présentation

- [ ] Les lignes ouvertes et les postes en alerte ci-dessus sont bien ceux affichés (sinon, corriger ce document ou le calcul).
- [ ] Le parcours complet tient en moins de 3 minutes, sans connexion réseau.
- [ ] Les fichiers SVG et Word s'ouvrent sur la machine de présentation.
- [ ] La vidéo de secours montre exactement ce parcours.

`tests/test_demo_scenario.py` joue automatiquement les 5 étapes à travers l'API. Le parcours a aussi été joué dans l'interface, en mode API, dans un navigateur : mêmes valeurs à chaque étape. Si le jeu de démo est régénéré (`scripts/make_demo.py`) et que ce test échoue, refaire la recherche des dates.
