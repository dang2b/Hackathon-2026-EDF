# Scénarios d'usage

Situations réelles d'exploitation auxquelles le prototype répond. Le parcours joué pendant la présentation est dans [`scenario_demo.md`](scenario_demo.md).

## Scénario 1 : préparer une fenêtre de travaux

**Qui :** le chargé de préparation des consignations.
**Besoin :** avant de valider des travaux prévus, s'assurer qu'ils ne laissent pas de postes exposés à une coupure.

1. Choisir le mode prévisionnel et la date des travaux (par exemple le 8 mars 2027, 10h).
2. Lire sur le schéma les lignes déjà consignées ce jour-là et les postes déjà en alerte.
3. Consigner virtuellement la ligne concernée par les nouveaux travaux.
4. Lire les alertes N-1 : les postes qui perdraient leur alimentation si un second ouvrage tombait.
5. Ouvrir les contraintes de la ligne consignée (popup) pour préparer les mesures d'exploitation.
6. Exporter le document Word de la journée pour le dossier de préparation.

**Résultat :** une décision argumentée (maintenir, déplacer ou accompagner les travaux), avec un document à joindre.

## Scénario 2 : comparer l'état du réseau avant et après des travaux

**Qui :** l'exploitant en charge du réseau.
**Besoin :** voir rapidement ce qui change entre deux instants, par exemple d'une semaine à la suivante.

1. Choisir deux instants (par exemple le 5 mars et le 8 mars 2027, 10h).
2. La vue de comparaison met en évidence les lignes remises sous tension, les nouvelles consignations et celles qui restent ouvertes.
3. Cliquer sur une ligne nouvellement consignée pour lire ses contraintes.

**Résultat :** une passation claire entre deux équipes ou deux semaines de travaux.

## Scénario 3 : revoir une situation passée

**Qui :** l'exploitant ou l'analyste, après un incident ou pour un retour d'expérience.
**Besoin :** retrouver l'état exact du réseau à une date et une heure passées.

1. Choisir le mode historique et l'instant (par exemple le 9 janvier 2025, 10h).
2. Lire les lignes ouvertes et leurs contraintes.
3. Exporter le schéma en SVG pour l'insérer dans un rapport.

**Résultat :** l'état du réseau documenté à l'heure près.
