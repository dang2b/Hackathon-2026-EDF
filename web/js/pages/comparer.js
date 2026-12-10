// Page « Comparer deux états » : deux instants A et B, synthèse des écarts, cartes côte à côte (zoom
// partagé, changements surlignés) ou carte « différence » colorée par évolution, tableaux des changements.
window.HTB = window.HTB || {};
window.HTB.pages = window.HTB.pages || {};
(function (HTB) {
  const { api, time, esc } = HTB;
  const EVO = {
    coupee: { libelle: "Coupée", couleur: "#D92D20" },
    retablie: { libelle: "Rétablie", couleur: "#1A9E55" },
    degradee: { libelle: "Dégradée", couleur: "#E8A000" },
    amelioree: { libelle: "Améliorée", couleur: "#2B7BD8" },
    autre: { libelle: "Autre", couleur: "#7A4FC8" },
  };
  const evolution = (a, b) => (a !== "out_of_service" && b === "out_of_service" ? "coupee" : a === "out_of_service" && b !== "out_of_service" ? "retablie" : b === "degraded" ? "degradee" : a === "degraded" ? "amelioree" : "autre");

  HTB.pages.comparer = function (root, ctx) {
    const { config, network } = ctx;
    const nom = (id) => network.stations.find((s) => s.id === id)?.name || id;
    const C = { a: ctx.t, b: clampB(time.addHours(ctx.t, 168)), mode: "difference", fond: "hors-ligne", decoupage: "aucun" };
    function clampB(t) { const p = api.periods()[ctx.t < "2026" ? "historical" : "forecast"]; return time.clamp(t, p[0], p[1]); }
    root.innerHTML = `
      <div class="rs-page">
        <div class="rs-comparateur">
          <div class="rs-instant a"><span class="rs-lettre">A</span><div id="ta"></div></div>
          <div class="rs-pivot">
            <button class="rs-bouton" id="inverser" title="Inverser A et B">⇄</button>
            <div class="rs-segment" id="raccourcis"><button data-h="24">+1 j</button><button data-h="168">+1 sem.</button><button data-h="720">+1 mois</button></div>
          </div>
          <div class="rs-instant b"><span class="rs-lettre b">B</span><div id="tb"></div></div>
        </div>
        <div class="rs-synthese" id="synthese"></div>
        <div class="rs-options-carte">
          <label>Fond de carte <select id="fond">${Object.entries(HTB.NetworkMap.BASEMAPS).map(([id, b]) => `<option value="${id}">${esc(b.label)}</option>`).join("")}</select></label>
          <label>Découpage <select id="decoupage"><option value="aucun">Aucun</option><option value="communes">Communes</option><option value="epci">Intercommunalités (EPCI)</option></select></label>
        </div>
        <div id="cartes"></div>
        <div class="rs-duo">
          <section class="card rs-tableau-carte"><h4>Changements d'état</h4><div id="changements"></div></section>
          <section class="card rs-tableau-carte"><h4>Contraintes</h4><div class="rs-deux-colonnes"><div><p class="rs-sous">Apparues en B</p><div id="apparues"></div></div><div><p class="rs-sous">Levées en B</p><div id="levees"></div></div></div></section>
        </div>
      </div>`;
    const $ = (s) => root.querySelector(s);
    const ta = HTB.timeBar($("#ta"), { t: C.a, compact: true, onChange: (t) => { C.a = t; refresh(); } });
    const tb = HTB.timeBar($("#tb"), { t: C.b, compact: true, onChange: (t) => { C.b = t; refresh(); } });
    $("#inverser").onclick = () => { [C.a, C.b] = [C.b, C.a]; ta.set(C.a); tb.set(C.b); refresh(); };
    $("#raccourcis").onclick = (e) => { if (e.target.dataset.h) { C.b = time.addHours(C.a, +e.target.dataset.h); tb.set(C.b); refresh(); } };
    let maps = [];
    $("#fond").onchange = (e) => { C.fond = e.target.value; maps.forEach((m) => { m.setBasemap(C.fond); m.draw(); m.drawAreas(); }); };
    $("#decoupage").onchange = (e) => { C.decoupage = e.target.value; maps.forEach((m) => m.setDecoupage(C.decoupage)); };

    function layout() {
      const layers = new Set(["lines", "stations", "station_names"]);
      if (C.mode === "cote") {
        $("#cartes").innerHTML = `<div class="rs-duo-cartes">${["A", "B"].map((l) => `<section class="rs-carte rs-carte-duo"><div class="rs-zone" id="carte-${l}"></div><div class="rs-titre-carte" id="titre-${l}"><span class="rs-lettre ${l === "B" ? "b" : ""}">${l}</span><span></span></div></section>`).join("")}</div>`;
        maps = ["A", "B"].map((l) => new HTB.NetworkMap($(`#carte-${l}`), { config, network, contour: HTB.CONTOUR }));
        maps[0].link(maps[1]); maps[1].link(maps[0]);
      } else {
        $("#cartes").innerHTML = `<section class="rs-carte rs-carte-difference"><div class="rs-zone" id="carte-D"></div>
          <div class="rs-titre-carte">Différence de A à B · état en B</div>
          <div class="rs-legende-diff">${Object.values(EVO).map((e) => `<span><i style="background:${e.couleur}"></i>${e.libelle}</span>`).join("")}<span><i style="background:#B8C2D8"></i>Inchangée</span></div></section>`;
        maps = [new HTB.NetworkMap($("#carte-D"), { config, network, contour: HTB.CONTOUR })];
      }
      maps.forEach((m) => { m.opts.layers = layers; m.setBasemap(C.fond); m.setDecoupage(C.decoupage); });
    }

    // Seule la réponse à la dernière demande est affichée (changements rapides de A ou de B).
    let refreshSeq = 0;
    async function refresh() {
      const seq = ++refreshSeq;
      const [sa, sb, diff, na, nb] = await Promise.all([api.state(C.a), api.state(C.b), api.diff(C.a, C.b), api.n1(C.a, []), api.n1(C.b, [])]);
      if (seq !== refreshSeq) return;
      const changes = diff.changes.map((c) => ({ ...c, evo: evolution(c.before?.state, c.after?.state) }));
      const changed = new Set(changes.map((c) => c.line_id));
      const coupees = (s) => s.lines.filter((l) => l.state === "out_of_service").length;
      const keys = (n) => new Set([...n.isolated_stations.map((s) => "P:" + s), ...n.risks.map((r) => "L:" + r.line_id)]);
      const ka = keys(na), kb = keys(nb);
      const apparues = [...kb].filter((k) => !ka.has(k)), levees = [...ka].filter((k) => !kb.has(k));
      const libelle = (k, n) => (k.startsWith("P:") ? `${nom(k.slice(2))} isolé` : `${k.slice(2)} critique : sa perte isolerait ${n.risks.find((r) => r.line_id === k.slice(2))?.isolated_stations.map(nom).join(", ")}`);

      $("#synthese").innerHTML = `
        <div><span>Lignes qui changent</span><b>${changes.length}</b></div>
        <div><span>Lignes coupées</span><b>${coupees(sa)} → ${coupees(sb)}</b></div>
        <div class="${apparues.length ? "alerte" : ""}"><span>Contraintes</span><b>${ka.size} → ${kb.size}</b><small>+${apparues.length} apparue(s) · −${levees.length} levée(s)</small></div>
        <div><span>Postes isolés</span><b>${na.isolated_stations.length} → ${nb.isolated_stations.length}</b></div>
        <div class="rs-segment mode"><button data-m="cote" aria-pressed="${C.mode === "cote"}">Côte à côte</button><button data-m="difference" aria-pressed="${C.mode === "difference"}">Différence</button></div>`;
      $("#synthese .mode").onclick = (e) => { if (e.target.dataset.m && e.target.dataset.m !== C.mode) { C.mode = e.target.dataset.m; layout(); refresh(); } };

      if (C.mode === "cote") {
        [[sa, C.a, "A"], [sb, C.b, "B"]].forEach(([s, t, l], i) => {
          maps[i].update({ state: s, highlight: changed, dim: changed.size > 0, labels: changed, compact: true });
          root.querySelector(`#titre-${l} span:last-child`).textContent = `${time.short(t)} · ${s.source === "historical" ? "historique" : "prévisionnel"}`;
        });
      } else {
        const colors = new Map(network.lines.map((l) => [l.id, "#B8C2D8"]));
        changes.forEach((c) => colors.set(c.line_id, EVO[c.evo].couleur));
        maps[0].update({ state: sb, colors, highlight: changed, labels: changed });
      }

      const st = config.line_states;
      $("#changements").innerHTML = changes.length ? `<table class="rs-table"><thead><tr><th>Ligne</th><th>A</th><th>B</th><th>Évolution</th></tr></thead><tbody>${changes.map((c) => {
        const a = st[c.before?.state] || st.unknown, b = st[c.after?.state] || st.unknown;
        return `<tr data-id="${esc(c.line_id)}"><td><b>${esc(c.line_id)}</b></td><td><span class="rs-puce" style="border-color:${a.color};color:${a.color}">${esc(a.label)}</span></td><td><span class="rs-puce" style="border-color:${b.color};color:${b.color}">${esc(b.label)}</span></td><td><span class="rs-puce plein" style="background:${EVO[c.evo].couleur}">${EVO[c.evo].libelle}</span></td></tr>`;
      }).join("")}</tbody></table>` : `<div class="rs-vide">Aucune ligne ne change d'état</div>`;
      $("#changements").querySelectorAll("tr[data-id]").forEach((tr) => {
        tr.onmouseenter = () => maps.forEach((m) => m.update({ focus: tr.dataset.id }));
        tr.onmouseleave = () => maps.forEach((m) => m.update({ focus: null }));
        tr.onclick = () => maps[0].focusLine(tr.dataset.id);
      });
      const liste = (ks, n, cls) => (ks.length ? `<ul class="rs-contraintes">${ks.map((k) => `<li class="${cls}"><i>${cls === "levee" ? "✓" : "▲"}</i>${esc(libelle(k, n))}</li>`).join("")}</ul>` : `<div class="rs-vide petit">Aucune</div>`);
      $("#apparues").innerHTML = liste(apparues, nb, "poste_isole");
      $("#levees").innerHTML = liste(levees, na, "levee");
    }

    layout();
    refresh();
    return () => { ta.destroy(); tb.destroy(); };
  };
})(window.HTB);
