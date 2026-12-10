// Page « Méthode & paramétrage » : d'où viennent les données, comment les impacts sont calculés,
// comment tout se règle sans toucher au code, et les limites.
window.HTB = window.HTB || {};
window.HTB.pages = window.HTB.pages || {};
(function (HTB) {
  HTB.pages.methode = function (root, ctx) {
    const n = ctx.network;
    root.innerHTML = `
      <div class="rs-page rs-methode">
        <div class="rs-duo">
          <section class="card"><h4>Les données</h4><ul class="prose">
            <li><b>Topologie</b> : ${n.stations.length} postes et ${n.lines.length} lignes du jeu anonymisé (<code>data/demo/</code>), postes placés par leurs coordonnées.</li>
            <li><b>Historique 2025</b> : disponibilité horaire de chaque ligne (base SQLite remplie par <code>scripts/import_data.py</code>).</li>
            <li><b>Prévisionnel 2027</b> : programme de travaux issu du fichier d'export (<code>evenements_prev</code>).</li>
            <li><b>Transits</b> : puissances horaires 2025 ; <b>contraintes</b> : textes par ligne ; <b>postes en antenne</b> : charge hebdomadaire et limite de reprise N-2.</li>
            <li><b>Météo</b> : archive Open-Meteo 2025 (CC BY 4.0), journalière, au milieu de chaque ligne, embarquée dans l'interface.</li>
            <li><b>Mode ${HTB.api.mode === "api" ? "API" : "démo"}</b> : ${HTB.api.mode === "api" ? "les états, différences, contraintes et risques N-1 viennent de l'API FastAPI." : "les données viennent de <code>web/js/demo-data.js</code>, extrait fictif du jeu anonymisé, sans serveur."}</li>
          </ul></section>
          <section class="card"><h4>Le calcul des impacts</h4><ul class="prose">
            <li><b>État à l'instant</b> : historique pour 2025, prévisionnel pour 2027 ; une date hors de ces périodes est refusée par l'API.</li>
            <li><b>Analyse N-1</b> (<code>src/core/n1.py</code>) : un poste est alimenté s'il reste relié au plus grand ensemble du réseau ; une ligne est <b>critique</b> si sa perte isolerait des postes.</li>
            <li><b>Simulation</b> : consigner virtuellement des lignes et voir aussitôt les postes isolés et les nouvelles lignes critiques.</li>
            <li><b>Conflits</b> : deux chantiers qui se recouvrent et qui, ensemble, isolent un poste qu'aucun n'isole seul.</li>
            <li><b>Météo du réseau</b> : capacité dynamique relative d'une ligne, bilan thermique simplifié I² ∝ (Tc − Ta)(h0 + h1√v), calculé avec un <b>vent prudent fixe</b> (la donnée disponible est le vent maximal du jour, trop optimiste), borné à [0,7 ; 1,5] ; seule la température de l'air fait varier la capacité. Alertes : rafales ≥ 70 km/h, chaleur si la <b>moyenne</b> du jour atteint 28 °C (seuils dans <code>config/config.yaml</code>, section <code>display.meteo</code>).</li>
          </ul></section>
        </div>
        <div class="rs-duo">
          <section class="card"><h4>Paramétrer sans toucher au code</h4><p><code>config/config.yaml</code>, section <code>display</code> : libellés, couleurs et traits des états, couleur et taille des postes, alertes N-1, couleurs de la comparaison, couches et leur visibilité, unités. L'interface les lit par <code>GET /config</code> (mode API) ou dans sa copie de démonstration.</p></section>
          <section class="card"><h4>Limites</h4><ul class="prose">
            <li>Analyse topologique : ni transits recalculés, ni surcharges, ni tensions.</li>
            <li>Sous-schémas des postes génériques : le jeu ne décrit ni jeux de barres ni disjoncteurs.</li>
            <li>Météo disponible sur 2025 seulement ; pas de prévision météo pour 2027.</li>
            <li><b>Prototype pédagogique</b> : il ne doit pas guider des manœuvres réelles.</li>
            <li>La liste complète est dans <code>docs/limites.md</code>.</li>
          </ul></section>
        </div>
      </div>`;
    return () => {};
  };
})(window.HTB);
