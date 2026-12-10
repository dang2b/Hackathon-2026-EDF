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

Puis ouvrir `http://127.0.0.1:5500/?api=http://127.0.0.1:8000`. Le badge en haut à droite doit afficher « Mode API ».

**Plan B, sans serveur** : ouvrir `web/index.html` par double-clic (« Mode démo »). Mêmes résultats aux étapes 1 à 3. À l'étape 4, le mode démo montre en plus une ligne à l'état spécial (`Poste16-Poste25_B`, dégradé le 5 mars) : 5 changements au lieu de 4. L'export Word est alors composé par le navigateur.

**Attention :** après avoir cliqué sur « Historique 2025 » ou « Prévisionnel 2027 », attendre que la carte se mette à jour avant de saisir la date. Sinon, l'interface peut afficher les lignes de l'ancienne date sous la nouvelle (défaut connu, à corriger). Vérifier que le compteur « lignes ouvertes » et la liste correspondent bien aux valeurs ci-dessous.

## Étape 1 : une date historique (≈ 35 s)

- **Date : 9 janvier 2025, 10h00**, mode historique : cliquer « Historique 2025 », attendre, puis saisir la date.
- Lignes ouvertes attendues : `Poste16-Poste26`, `Poste16-Poste40`, `Poste21-Poste25_B`.
- À montrer :
  - les trois lignes colorées « consignée », le reste « sous tension », avec la légende ;
  - couches : masquer puis réafficher les noms des postes ;
  - clic sur `Poste16-Poste40` : popup avec ses 3 contraintes (fictives), dont « Production locale à limiter à 39 MW côté Poste40 ».
- Message : « on voit en un coup d'œil ce qui est ouvert, et pourquoi c'est sensible ».

## Étape 2 : bascule vers le prévisionnel (≈ 30 s)

- **Date : 8 mars 2027, 10h00**, mode prévisionnel : cliquer « Prévisionnel 2027 », attendre, puis saisir la date.
- Lignes ouvertes attendues : `Poste17-Poste20`, `Poste34-Poste37`, `Poste44-Poste28`.
- Message : « le même outil sert à revoir le passé et à préparer les travaux ».

## Étape 3 : risques N-1 et consignation virtuelle (≈ 60 s), le cœur du défi

Toujours le 8 mars 2027, 10h00. Ouvrir l'onglet « Risques N-1 » du panneau de droite.

- **Postes déjà sans alimentation** à cause des travaux prévus : `Poste28` (seule ligne : `Poste44-Poste28`), `Poste34` et `Poste46` (coupés par `Poste34-Poste37`). Ils doivent apparaître en alerte.
- **Risques N-1** : la perte d'une seconde ligne couperait d'autres postes. La plus critique : `Poste21-Poste44`, dont la perte isolerait 6 postes (`Poste15`, `Poste17`, `Poste19`, `Poste23`, `Poste37`, `Poste44`).
- **Consignation virtuelle** : activer l'interrupteur « Consignation virtuelle », cliquer sur `Poste21-Poste44`, et voir ces 6 postes passer en alerte. « Tout annuler » remet le réseau dans son état prévu.
- Message : « avant de valider une fenêtre de travaux, on sait quels postes on met en danger ».

Ces résultats supposent qu'un poste est « alimenté » s'il reste relié au plus grand ensemble connexe du réseau, comme le calcule `src/core/n1.py` (route `/n1`).

## Étape 4 : comparaison de deux états (≈ 30 s)

- Onglet « Comparaison » : **A = 5 mars 2027, 10h00** ; **B = 8 mars 2027, 10h00**. Le résumé doit afficher « 4 lignes changent d'état ».
- Changements attendus :
  - remises sous tension : `Poste16-Poste25_A`, `Poste27-Poste30` ;
  - nouvelles consignations : `Poste17-Poste20`, `Poste34-Poste37` ;
  - inchangée, ouverte aux deux instants : `Poste44-Poste28`.
- Message : « d'une semaine à l'autre, on voit ce qui change ».

## Étape 5 : exports (≈ 15 s)

- Revenir sur « Réseau à l'instant », 8 mars 2027 : boutons « Export SVG » et « Export Word » (schéma, lignes ouvertes, alertes N-1, contraintes).
- Message : « le résultat part directement dans un compte rendu ».

## Vérifications avant la présentation

- [ ] Les lignes ouvertes et les postes en alerte ci-dessus sont bien ceux affichés (sinon, corriger ce document ou le calcul).
- [ ] Le parcours complet tient en moins de 3 minutes, sans connexion réseau.
- [ ] Les fichiers SVG et Word s'ouvrent sur la machine de présentation.
- [ ] La vidéo de secours montre exactement ce parcours.

`tests/test_demo_scenario.py` joue automatiquement les 5 étapes à travers l'API. Le parcours a aussi été joué dans l'interface, en mode API, dans un navigateur : mêmes valeurs à chaque étape. Si le jeu de démo est régénéré (`scripts/make_demo.py`) et que ce test échoue, refaire la recherche des dates.
