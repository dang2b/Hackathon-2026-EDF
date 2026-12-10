// Page « Tableau de bord » : ce que disent les données d'une période (historique 2025 ou programme 2027) :
// coupures, temps passé avec un poste isolé, postes et lignes les plus exposés, déficits de reprise N-2.
// Le curseur à deux poignées limite l'étude à une période (début et fin) ; l'export suit cette période.
window.HTB = window.HTB || {};
window.HTB.pages = window.HTB.pages || {};
(function (HTB) {
  const { api, time, esc, icon: ic } = HTB;
  const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
  const nf = (v, d = 0) => Number(v).toLocaleString("fr-FR", { maximumFractionDigits: d });

  HTB.pages.tableau = function (root, ctx) {
    const { config, network } = ctx;
    const nom = (id) => network.stations.find((s) => s.id === id)?.name || id;
    const ligne = (id) => { const l = network.lines.find((x) => x.id === id); return l ? `${nom(l.from)} — ${nom(l.to)}${l.circuit ? ` (${l.circuit})` : ""}` : id; };
    const couleurCoupure = config.line_states.out_of_service.color, couleurIsole = config.n1.isolated_station.color;
    let period = ctx.t < "2026" ? "historical" : "forecast", seq = 0, data = null;
    let [debut, fin] = [null, null]; // bornes choisies au curseur ; null : toute la période

    root.innerHTML = `<div class="rs-page rs-tableau">
      <div class="rs-entete-page"><div><h2>Tableau de bord</h2><p id="sous-titre"></p></div>
        <div class="rs-segment" id="periode" role="group" aria-label="Période">
          <button type="button" data-p="historical">Historique 2025</button><button type="button" data-p="forecast">Prévisionnel 2027</button></div></div>
      <section class="card tb-periode" aria-label="Période étudiée">
        <div class="tb-periode-tete"><span class="etq" title="Faites glisser les deux poignées : début et fin de la période (heures incluses)">Période étudiée</span>
          <div class="tb-actions"><button type="button" class="rs-bouton" id="toute">Toute l'année</button>
            <button type="button" class="rs-bouton primaire" id="exporter" title="Exporter les données du tableau de bord sur la période choisie">${ic("download", 16)}<span></span></button></div></div>
        <div id="curseur"></div></section>
      <div class="tb-tuiles" id="tuiles"></div>
      <section class="card tb-carte"><h3>Heures par mois avec au moins une ligne coupée, et avec un poste isolé</h3>
        <div class="tb-legende"><span><i style="background:${esc(couleurCoupure)}"></i>au moins une ligne coupée</span><span><i style="background:${esc(couleurIsole)}"></i>au moins un poste isolé</span></div>
        <div class="tb-graphe" id="graphe"></div></section>
      <div class="tb-grille">
        <section class="card tb-carte"><h3>Lignes les plus coupées</h3><div id="lignes"></div></section>
        <section class="card tb-carte"><h3>Postes les plus souvent isolés</h3><div id="postes"></div></section>
        <section class="card tb-carte"><h3>Lignes critiques le plus longtemps</h3><p class="tb-note">Heures pendant lesquelles la perte de la ligne isolerait un poste. Les lignes d'un poste en antenne sont critiques en permanence.</p><div id="critiques"></div></section>
        <section class="card tb-carte"><h3>Déficits de reprise N-2</h3><p class="tb-note">Semaines où la charge du poste dépasse sa limite de reprise de la saison (hiver ou été).</p><div id="reprise"></div></section>
      </div></div>`;
    const $ = (s) => root.querySelector(s);
    const voir = (t) => { ctx.t = t; location.hash = "#/reseau"; };
    $("#exporter span").textContent = api.mode === "api" ? "Exporter (Excel)" : "Exporter (CSV)";
    const curseur = HTB.timeSlider($("#curseur"), {
      range: true, onPick: voir,
      onRange: (a, b) => { debut = a; fin = b; charger(); },
      lineLabel: ligne, stationName: nom,
    });

    /** Tableau à barres horizontales : une valeur par ligne, la barre proportionnelle au maximum. */
    function table(rows, cols, max, couleur) {
      if (!rows.length) return `<p class="tb-vide">Aucun cas sur la période.</p>`;
      return `<table class="tb-table"><thead><tr>${cols.map((c) => `<th${c.num ? ' class="num"' : ""}>${esc(c.titre)}</th>`).join("")}</tr></thead><tbody>
        ${rows.map((r) => `<tr${r.t ? ` data-t="${esc(r.t)}" tabindex="0" title="Voir sur la carte"` : ""}>${cols.map((c) => c.barre
          ? `<td class="tb-barre-cell"><span class="tb-barre" style="width:${Math.max(2, (r[c.cle] / max) * 100)}%;background:${esc(couleur)}"></span><b>${esc(c.format(r))}</b></td>`
          : `<td${c.num ? ' class="num"' : ""}>${esc(c.format(r))}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
    }

    /** Barres groupées par mois, un seul axe (heures) ; survol : valeurs du mois. */
    function graphe(monthly) {
      const W = 960, Hh = 220, pad = { l: 44, r: 8, t: 10, b: 26 };
      const max = Math.max(24, ...monthly.map((m) => m.hours_with_outage));
      const pas = [24, 48, 100, 200, 250, 500].find((p) => max / p <= 5) || 1000;
      const top = Math.ceil(max / pas) * pas, y = (v) => pad.t + (1 - v / top) * (Hh - pad.t - pad.b);
      const bw = (W - pad.l - pad.r) / monthly.length, bar = Math.min(26, (bw - 10) / 2);
      const grille = [];
      for (let v = 0; v <= top; v += pas) grille.push(`<line x1="${pad.l}" x2="${W - pad.r}" y1="${y(v)}" y2="${y(v)}" class="tb-grille-ligne"/><text x="${pad.l - 6}" y="${y(v) + 4}" text-anchor="end" class="tb-axe">${nf(v)} h</text>`);
      const barres = monthly.map((m, i) => {
        const x0 = pad.l + i * bw + bw / 2 - bar - 1, mois = MOIS[+m.month.slice(5) - 1];
        const r = (x, v, c) => (v > 0 ? `<rect x="${x}" y="${y(v)}" width="${bar}" height="${y(0) - y(v)}" rx="3" fill="${esc(c)}"/>` : "");
        return `<g class="tb-mois" data-i="${i}">${r(x0, m.hours_with_outage, couleurCoupure)}${r(x0 + bar + 2, m.hours_with_isolation, couleurIsole)}
          <rect class="tb-cible" x="${pad.l + i * bw}" y="${pad.t}" width="${bw}" height="${Hh - pad.t - pad.b}" fill="transparent"/>
          <text x="${pad.l + i * bw + bw / 2}" y="${Hh - 8}" text-anchor="middle" class="tb-axe">${mois}</text></g>`;
      }).join("");
      $("#graphe").innerHTML = `<svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="Heures par mois avec une ligne coupée et avec un poste isolé">${grille.join("")}${barres}</svg><div class="tb-bulle" hidden></div>`;
      const bulle = $("#graphe .tb-bulle");
      $("#graphe svg").querySelectorAll(".tb-mois").forEach((g) => {
        g.onmouseenter = (e) => {
          const m = monthly[+g.dataset.i], [an, mo] = m.month.split("-");
          bulle.innerHTML = `<b>${MOIS[+mo - 1]} ${an}</b><span>${nf(m.hours_with_outage)} h avec au moins une ligne coupée</span><span>${nf(m.hours_with_isolation)} h avec un poste isolé</span><span>${nf(m.episodes)} coupure(s) commencée(s), ${nf(m.line_hours_out)} heures-lignes</span>`;
          bulle.hidden = false;
          const R = $("#graphe").getBoundingClientRect(), r = g.querySelector(".tb-cible").getBoundingClientRect();
          bulle.style.left = `${Math.min(R.width - 240, Math.max(0, r.left - R.left + r.width / 2 - 120))}px`;
        };
        g.onmouseleave = () => { bulle.hidden = true; };
      });
    }

    async function charger() {
      const s = ++seq;
      root.querySelectorAll("#periode button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.p === period)));
      $("#tuiles").innerHTML = `<p class="tb-vide">Calcul…</p>`;
      curseur.setRange(period, debut, fin);
      $("#toute").disabled = !debut && !fin;
      let d;
      try { d = await api.dashboard(period, debut, fin); } catch (err) {
        if (s === seq) $("#tuiles").innerHTML = `<p class="tb-vide" role="alert">${esc(err.message)}</p>`;
        return;
      }
      if (s !== seq || !root.isConnected) return;
      data = { ...d, period };
      const k = d.kpis, pct = (h) => `${nf((h / d.hours) * 100)} % du temps`;
      $("#sous-titre").textContent = `${period === "historical" ? "Historique des consignations" : "Programme prévisionnel des travaux"} · du ${time.label(d.start)} au ${time.label(d.end)} · ${api.mode === "api" ? "calculé par l'API" : "mode démo"}`;
      const tuile = (titre, valeur, detail, cls = "", t = null) => `<div class="tuile ${cls}"${t ? ` data-t="${esc(t)}" tabindex="0" title="Voir sur la carte"` : ""}><span>${esc(titre)}</span><b>${valeur}</b><small>${esc(detail)}</small></div>`;
      $("#tuiles").innerHTML = [
        tuile("Coupures de lignes", nf(k.episodes), `${nf(k.mean_episode_h, 1)} h en moyenne, ${nf(k.line_hours_out)} heures-lignes`),
        tuile("Au moins une ligne coupée", `${nf(k.hours_with_outage)} h`, pct(k.hours_with_outage)),
        tuile("Au moins un poste isolé", `${nf(k.hours_with_isolation)} h`, pct(k.hours_with_isolation), k.hours_with_isolation ? "alerte" : ""),
        tuile("Postes isolés au moins une fois", nf(k.stations_isolated), `sur ${nf(network.stations.length)} postes`, k.stations_isolated ? "alerte" : ""),
        tuile("Coupures simultanées (max.)", nf(k.max_simultaneous), k.max_simultaneous_at ? `dès le ${time.label(k.max_simultaneous_at)}` : "", "", k.max_simultaneous_at),
        tuile("Lignes critiques en moyenne", nf(k.mean_critical_lines, 1), "perte d'une ligne de plus isolant un poste"),
      ].join("");
      graphe(d.monthly);
      const lignes = d.lines.slice(0, 8), postes = d.stations.slice(0, 8), crit = d.critical_lines.slice(0, 8), rep = d.backup.slice(0, 8);
      $("#lignes").innerHTML = table(lignes.map((l) => ({ ...l, t: l.longest_start })), [
        { titre: "Ligne", format: (r) => ligne(r.line_id) },
        { titre: "Coupures", num: true, format: (r) => nf(r.episodes) },
        { titre: "Heures coupée", barre: true, cle: "hours", format: (r) => `${nf(r.hours)} h` },
        { titre: "Plus longue", num: true, format: (r) => `${nf(r.longest_h)} h` },
      ], lignes[0]?.hours || 1, couleurCoupure);
      $("#postes").innerHTML = table(postes, [
        { titre: "Poste", format: (r) => nom(r.station) },
        { titre: "Fois", num: true, format: (r) => nf(r.times_isolated) },
        { titre: "Heures isolé", barre: true, cle: "hours_isolated", format: (r) => `${nf(r.hours_isolated)} h` },
      ], postes[0]?.hours_isolated || 1, couleurIsole);
      $("#critiques").innerHTML = table(crit, [
        { titre: "Ligne", format: (r) => ligne(r.line_id) },
        { titre: "Heures critique", barre: true, cle: "hours_critical", format: (r) => `${nf(r.hours_critical)} h · ${nf((r.hours_critical / d.hours) * 100)} %` },
      ], d.hours, config.n1.critical_line.color);
      $("#reprise").innerHTML = table(rep, [
        { titre: "Poste", format: (r) => nom(r.station) },
        { titre: "Semaines en déficit", barre: true, cle: "weeks_deficit", format: (r) => `${nf(r.weeks_deficit)} / ${nf(d.weeks)}` },
        { titre: "Déficit max.", num: true, format: (r) => `${nf(r.max_deficit_mw, 1)} ${config.units.power} (sem. ${r.week_of_max})` },
      ], d.weeks || 1, couleurIsole);
      root.querySelectorAll("[data-t]").forEach((el) => {
        el.onclick = () => voir(el.dataset.t);
        el.onkeydown = (e) => { if (e.key === "Enter") voir(el.dataset.t); };
      });
    }
    $("#periode").onclick = (e) => { const b = e.target.closest("[data-p]"); if (b && b.dataset.p !== period) { period = b.dataset.p; debut = fin = null; charger(); } };
    $("#toute").onclick = () => { if (debut || fin) { debut = fin = null; charger(); } };
    // Export de la période choisie : classeur Excel de l'API, ou CSV composé dans le navigateur en mode démo.
    $("#exporter").onclick = () => {
      if (!data) return;
      const url = api.dashboardXlsxUrl(period, data.start, data.end);
      if (url) location.href = url;
      else HTB.exports.dashboardCsv(data, { nom, ligne, power: config.units.power });
    };
    charger();
    return () => { seq++; };
  };
})(window.HTB);
