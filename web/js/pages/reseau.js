// Page « Réseau à l'instant » : la carte à la date et l'heure choisies, les contraintes (postes isolés,
// lignes critiques N-1), le détail d'un ouvrage, la simulation (consignation virtuelle), la météo du
// réseau, les exports et la frise de risque.
window.HTB = window.HTB || {};
window.HTB.pages = window.HTB.pages || {};
(function (HTB) {
  const { api, time, esc } = HTB;
  const RISQUES = { orage: "orage", vent_fort: "rafales ≥ 70 km/h", chaleur: "chaleur ≥ 28 °C" };

  HTB.pages.reseau = function (root, ctx) {
    const { config, network } = ctx;
    // Nom affiché d'un poste : nom réel s'il est configuré (config/noms_postes.csv), sinon identifiant.
    const nom = (id) => network.stations.find((s) => s.id === id)?.name || id;
    const S = {
      layers: new Set(config.layers.filter((l) => l.visible).map((l) => l.id).concat("meteo")),
      selection: null, simulation: false, virtual: [], tab: "contraintes", meteoOn: false,
      state: null, n1: null, transits: {}, meteo: null,
    };
    root.innerHTML = `
      <div class="rs-page rs-page-carte">
        <div class="rs-barre">
          <div id="temps"></div>
          <div class="rs-outils">
            <button class="rs-interrupteur etsi" id="simulation" aria-pressed="false" title="Cliquer sur des lignes pour les consigner virtuellement"><i></i> Simulation</button>
            <div class="rs-exporter">
              <button class="rs-bouton" id="exporter" aria-expanded="false">Exporter <span aria-hidden="true">▾</span></button>
              <div class="rs-menu" id="menu-export" role="menu" hidden>
                <button role="menuitem" data-f="word"><b>Word</b><span>Document du jour : schéma, contraintes, sous-schémas</span></button>
                <button role="menuitem" data-f="pdf"><b>PDF</b><span>Schéma vectoriel, prêt à imprimer</span></button>
                <button role="menuitem" data-f="svg"><b>SVG</b><span>Schéma vectoriel modifiable</span></button>
                <button role="menuitem" data-f="png"><b>PNG</b><span>Image haute définition</span></button>
              </div>
            </div>
          </div>
        </div>
        <div class="rs-grille">
          <section class="rs-carte">
            <div class="rs-zone" id="carte"></div>
            <div class="rs-kpis-flottants" id="kpis"></div>
            <div class="rs-simulation" id="bandeau" hidden></div>
            <div class="rs-couches-menu">
              <button class="rs-bouton" id="couches" aria-expanded="false">Couches ▾</button>
              <div class="rs-menu" id="menu-couches" hidden></div>
            </div>
            <div class="rs-legende-flottante" id="legende"><button class="rs-bouton" aria-expanded="false">Légende ▴</button></div>
            <span class="rs-source" id="source"></span>
          </section>
          <aside class="rs-panneau">
            <div class="rs-onglets" role="tablist">
              <button role="tab" data-tab="contraintes">Contraintes <em class="alerte" id="nb"></em></button>
              <button role="tab" data-tab="selection">Sélection</button>
              <button role="tab" data-tab="meteo">Météo <em class="actif" id="meteo-actif" hidden>●</em></button>
            </div>
            <div class="rs-onglet" id="onglet"></div>
          </aside>
        </div>
        <section class="card rs-frise-carte"><div class="rs-frise" id="frise"></div></section>
      </div>`;
    const $ = (s) => root.querySelector(s);

    const map = new HTB.NetworkMap($("#carte"), { config, network, contour: HTB.CONTOUR, onSelect: choisir });
    const bar = HTB.timeBar($("#temps"), { t: ctx.t, keys: true, onChange: (t) => { ctx.t = t; refresh(); } });
    const onZoomKey = (e) => {
      if (e.target.closest("input,select,textarea") || !root.isConnected) return;
      if (e.key === "+" || e.key === "=") map.zoom(1.4);
      if (e.key === "-") map.zoom(1 / 1.4);
      if (e.key === "0") map.fit();
      if (e.key === "Escape") { S.selection = null; draw(); }
    };
    document.addEventListener("keydown", onZoomKey);

    // Couches, légende, exports
    $("#menu-couches").innerHTML = [...config.layers, { id: "meteo", label: "Risques météo" }]
      .map((l) => `<label><input type="checkbox" value="${l.id}" ${S.layers.has(l.id) ? "checked" : ""}> ${esc(l.label)}</label>`).join("");
    $("#couches").onclick = () => { $("#menu-couches").hidden = !$("#menu-couches").hidden; };
    $("#menu-couches").onchange = (e) => { e.target.checked ? S.layers.add(e.target.value) : S.layers.delete(e.target.value); draw(); };
    $("#legende button").onclick = () => {
      const box = $("#legende"), open = !box.classList.contains("ouverte");
      box.classList.toggle("ouverte", open);
      box.querySelector("button").textContent = open ? "Légende ▾" : "Légende ▴";
      box.querySelector(".rs-legende")?.remove();
      if (open) box.insertAdjacentHTML("beforeend", HTB.legendHtml(config, [`<span><svg width="20" height="20" viewBox="-10 -10 20 20"><circle r="8" fill="#FFF3C4" stroke="#E8A000" stroke-width="1.5"/><path d="M1.5,-5 L-3,1 L0,1 L-1.5,5 L3,-1 L0,-1 Z" fill="#B7791F"/></svg>Orage / vent fort (météo)</span>`]));
    };
    $("#exporter").onclick = () => { $("#menu-export").hidden = !$("#menu-export").hidden; };
    $("#menu-export").onclick = async (e) => {
      const f = e.target.closest("button")?.dataset.f;
      if (!f) return;
      $("#menu-export").hidden = true;
      $("#exporter").firstChild.textContent = `Export ${f.toUpperCase()}… `;
      try {
        if (f === "svg") HTB.exports.svg(map, ctx.t);
        if (f === "png") await HTB.exports.png(map, ctx.t);
        if (f === "pdf") HTB.exports.pdf(map, ctx.t);
        if (f === "word") {
          const open = S.state.lines.filter((l) => l.state !== "energized");
          const pairs = await Promise.all(open.map(async (l) => [l.id, (await api.constraints(l.id)).constraints || []]));
          await HTB.exports.word({ map, t: ctx.t, state: S.state, config, n1: S.n1, meteo: S.meteoOn ? S.meteo : null, constraintsByLine: Object.fromEntries(pairs), virtual: S.virtual });
        }
      } catch (err) { alert(`Export impossible : ${err.message}`); }
      $("#exporter").firstChild.textContent = "Exporter ";
    };

    // Simulation (consignation virtuelle)
    $("#simulation").onclick = () => {
      S.simulation = !S.simulation;
      S.virtual = [];
      $("#simulation").classList.toggle("on", S.simulation);
      $("#simulation").setAttribute("aria-pressed", String(S.simulation));
      refresh();
    };
    const basculer = (id) => { S.virtual = S.virtual.includes(id) ? S.virtual.filter((x) => x !== id) : [...S.virtual, id]; refresh(); };

    // Onglets
    root.querySelectorAll(".rs-onglets button").forEach((b) => (b.onclick = () => {
      if (b.dataset.tab === "meteo") S.meteoOn = true;
      S.tab = b.dataset.tab;
      draw();
    }));

    function choisir(sel) {
      if (sel?.type === "line" && S.simulation && lineState(sel.id) !== "out_of_service") basculer(sel.id);
      S.selection = sel;
      if (sel) S.tab = "selection";
      draw();
    }
    const lineState = (id) => (S.virtual.includes(id) ? "virtual_outage" : S.state?.lines.find((l) => (l.id || l.line_id) === id)?.state || "unknown");

    // Numéro de la dernière demande : une réponse arrivée après une demande plus récente
    // (autre date, ou simulation modifiée) est ignorée, pour ne jamais afficher un état périmé.
    let refreshSeq = 0;
    async function refresh() {
      const seq = ++refreshSeq;
      const t = ctx.t;
      const [state, n1, transits] = await Promise.all([
        api.state(t), api.n1(t, S.virtual), t < "2026" ? api.transits(t).catch(() => ({})) : Promise.resolve({}),
      ]);
      if (seq !== refreshSeq || t !== ctx.t) return;
      Object.assign(S, { state, n1, transits, meteo: api.meteo(t) });
      draw();
      frise();
    }

    function draw() {
      if (!S.state) return;
      const meteoOn = S.meteoOn && S.meteo?.available;
      map.update({ state: S.state, layers: S.layers, n1: S.n1, virtual: S.virtual, selection: S.selection, transits: S.transits, meteo: meteoOn ? S.meteo : null });
      const open = S.state.lines.filter((l) => l.state === "out_of_service").length + S.virtual.length;
      const degraded = S.state.lines.filter((l) => l.state === "degraded").length;
      const iso = S.n1.isolated_stations.length, crit = S.n1.risks.length, nb = iso + crit;
      const pl = (n, w) => `${w}${n > 1 ? "s" : ""}`;
      $("#kpis").innerHTML = `<span><b>${open}</b> ${pl(open, "coupée")}</span><span><b>${degraded}</b> ${pl(degraded, "dégradée")}</span>
        <span class="${nb ? "alerte" : "ok"}"><b>${nb}</b> ${pl(nb, "contrainte")}</span>
        <span class="${iso ? "alerte" : ""}"><b>${iso}</b> ${pl(iso, "poste")} ${pl(iso, "isolé")}</span>`;
      $("#bandeau").hidden = !S.simulation;
      $("#bandeau").innerHTML = `<b>Simulation</b>${S.virtual.length ? `${S.virtual.map(esc).join(", ")} ${pl(S.virtual.length, "ouverte")} <button id="tout">Tout refermer</button>` : "cliquez sur une ligne pour l'ouvrir"}`;
      $("#tout")?.addEventListener("click", () => { S.virtual = []; refresh(); });
      $("#source").textContent = `${S.state.source === "historical" ? "Historique" : "Prévisionnel"}${api.mode === "api" ? " · API" : " · démo"}${meteoOn ? " · météo" : ""}`;
      $("#nb").textContent = nb || "";
      $("#nb").hidden = !nb;
      $("#meteo-actif").hidden = !S.meteoOn;
      root.querySelectorAll(".rs-onglets button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === S.tab)));
      ({ contraintes, selection, meteo }[S.tab])($("#onglet"));
    }

    function contraintes(el) {
      const iso = S.n1.isolated_stations, risks = S.n1.risks;
      if (!iso.length && !risks.length) { el.innerHTML = `<div class="rs-vide ok">✓ Aucune contrainte<small>aucun poste isolé, aucune ligne critique</small></div>`; return; }
      el.innerHTML = `<ul class="rs-contraintes">
        ${iso.map((s) => `<li class="poste_isole" data-station="${esc(s)}"><i>⦸</i>${esc(nom(s))} isolé : plus relié au réseau principal</li>`).join("")}
        ${risks.map((r) => `<li class="charge_elevee" data-line="${esc(r.line_id)}"><i>△</i>${esc(r.line_id)} critique : sa perte isolerait ${r.isolated_stations.map(nom).map(esc).join(", ")}</li>`).join("")}</ul>`;
      el.querySelectorAll("li").forEach((li) => (li.onclick = () => choisir(li.dataset.line ? { type: "line", id: li.dataset.line } : { type: "station", id: li.dataset.station })));
    }

    async function selection(el) {
      const sel = S.selection;
      if (!sel) { el.innerHTML = `<div class="rs-vide">Aucun ouvrage sélectionné</div>`; return; }
      const ctxSub = { network, state: S.state, config, virtual: S.virtual, transits: S.transits };
      if (sel.type === "station") {
        const ant = HTB.antennaInfo(sel.id, ctx.t);
        const isolated = S.n1.isolated_stations.includes(sel.id);
        el.innerHTML = `<div class="rs-detail"><span class="rs-kicker">Poste${nom(sel.id) !== sel.id ? ` · ${esc(sel.id)}` : ""}</span><h3>${esc(nom(sel.id))}</h3>
          ${isolated ? `<span class="rs-badge" style="background:${config.n1.isolated_station.color}">Isolé — plus relié au réseau principal</span>` : ""}
          ${ant && ant.load != null ? `<dl><dt>Charge (semaine)</dt><dd>${ant.load.toLocaleString("fr-FR")} ${esc(config.units.power)}</dd><dt>Reprise N-2</dt><dd>${ant.limit ?? "—"} ${esc(config.units.power)} (${ant.season})</dd></dl>
            ${ant.limit != null && ant.load > ant.limit ? `<p class="rs-alerte-texte">Déficit de reprise : ${(ant.load - ant.limit).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} ${esc(config.units.power)}</p>` : ""}` : ""}
          ${capaciteHtml(api.capacity(sel.id))}
          ${HTB.substationSvg(sel.id, ctxSub)}</div>`;
        return;
      }
      const l = network.lines.find((x) => x.id === sel.id);
      const rec = S.state.lines.find((x) => (x.id || x.line_id) === sel.id) || {};
      const key = lineState(sel.id), st = config.line_states[key];
      const risk = S.n1.risks.find((r) => r.line_id === sel.id);
      const m = S.meteoOn && S.meteo?.available ? S.meteo.lines.find((x) => x.line_id === sel.id) : null;
      const tr = S.transits[sel.id];
      el.innerHTML = `<div class="rs-detail"><span class="rs-kicker">Ligne</span><h3>${esc(nom(l.from))} — ${esc(nom(l.to))}</h3>
        <span class="rs-badge" style="background:${st.color}">${esc(st.label)}</span>
        ${rec.start ? `<p><b>Période :</b> ${esc(time.label(rec.start))} → ${rec.end ? esc(time.label(rec.end)) : "—"}</p>` : ""}
        ${rec.record_id ? `<p><b>Référence :</b> ${esc(rec.record_id)}</p>` : ""}
        ${rec.note ? `<p><b>Annotation :</b> ${esc(rec.note)}</p>` : ""}
        <dl><dt>Ligne</dt><dd>${esc(l.name || l.id)}</dd><dt>Circuit</dt><dd>${esc(l.circuit || "unique")}</dd>
        <dt>Transit</dt><dd>${tr != null ? `${tr.toLocaleString("fr-FR")} ${esc(config.units.power)}${api.mode === "api" ? "" : " (moyenne)"}` : "—"}</dd></dl>
        ${m ? `<p class="rs-meteo-ligne"><b>Météo</b> ${m.temperature} °C, vent ${m.wind} km/h (rafales ${m.gust})${m.storm ? ", orage" : ""} — capacité dynamique <b>×${m.factor.toLocaleString("fr-FR")}</b></p>` : ""}
        ${risk ? `<p class="rs-alerte-texte"><b>Ligne critique (N-1)</b> : sa perte isolerait ${risk.isolated_stations.map(nom).map(esc).join(", ")}</p>` : ""}
        ${key !== "out_of_service" ? `<button class="${S.virtual.includes(sel.id) ? "primaire" : "ghost"}" id="simuler">${S.virtual.includes(sel.id) ? "Refermer la ligne (simulation)" : "Simuler son ouverture"}</button>` : ""}
        <h4 class="rs-sous">Contraintes</h4><div id="ctr" class="note">Chargement…</div></div>`;
      el.querySelector("#simuler")?.addEventListener("click", () => {
        if (!S.simulation) { S.simulation = true; $("#simulation").classList.add("on"); $("#simulation").setAttribute("aria-pressed", "true"); }
        basculer(sel.id);
      });
      // Zone prise avant l'attente : si une autre ligne est sélectionnée entre-temps, elle n'est plus
      // dans la page et les contraintes de l'ancienne ligne ne s'affichent pas sous la nouvelle.
      const box = el.querySelector("#ctr");
      const r = await api.constraints(sel.id);
      if (box?.isConnected) box.outerHTML = (r.constraints || []).length ? `<ol class="rs-liste-ctr">${r.constraints.map((c) => `<li>${esc(c.text)}</li>`).join("")}</ol>` : `<p class="note">Aucune contrainte enregistrée.</p>`;
    }

    // Capacité d'accueil du poste source (open data EDF Corse), si le poste y figure.
    function capaciteHtml(c) {
      if (!c) return "";
      const mw = (v) => (v == null ? "—" : `${v.toLocaleString("fr-FR")} ${esc(config.units.power)}`);
      return `<h4 class="rs-sous">Capacité d'accueil</h4>
        <dl><dt>Injection sur le réseau HTB</dt><dd>${esc(c.injection_htb || "—")}</dd>
        <dt>Capacité de transformation</dt><dd>${mw(c.capacite_transformation_mw)}</dd>
        <dt>File d'attente HTA</dt><dd>${mw(c.file_attente_hta_mw)}</dd>
        <dt>Réservée S3REnR</dt><dd>${mw(c.capacite_reservee_mw)}</dd></dl>
        <p class="note">Open data EDF Corse, mise à jour du ${esc(c.date_mise_a_jour)} (Licence Ouverte 2.0)</p>`;
    }

    function meteo(el) {
      const m = S.meteo;
      if (!S.meteoOn) { el.innerHTML = `<div class="rs-vide">Météo du réseau désactivée <button class="rs-bouton" id="activer">Activer</button></div>`; el.querySelector("#activer").onclick = () => { S.meteoOn = true; draw(); }; return; }
      if (!m?.available) { el.innerHTML = `<label class="rs-appliquer"><input type="checkbox" checked id="off"> Appliquer la météo à la carte</label><div class="rs-vide">${esc(m?.message || "Météo indisponible")}</div>`; el.querySelector("#off").onchange = () => { S.meteoOn = false; S.tab = "contraintes"; draw(); }; return; }
      const avg = m.lines.reduce((s, x) => s + x.factor, 0) / m.lines.length;
      const temp = m.lines.reduce((s, x) => s + (x.temperature ?? 0), 0) / m.lines.length;
      const min = m.lines.reduce((a, x) => (x.factor < a.factor ? x : a));
      const exposed = m.lines.filter((x) => x.risks.length);
      const ecart = Math.round((avg - 1) * 100);
      const jour = (d) => new Date(d + "T12:00:00Z").toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", timeZone: "UTC" });
      el.innerHTML = `<label class="rs-appliquer"><input type="checkbox" checked id="off"> Appliquer la météo à la carte</label>
        <div class="rs-meteo">
          <div class="rs-meteo-chiffres"><div><b>${Math.round(temp)} °C</b><span>air moyen sur les lignes</span></div>
          <div class="${ecart < 0 ? "alerte" : "bon"}"><b>${ecart >= 0 ? "+" : ""}${ecart} %</b><span>capacité dynamique moyenne</span></div></div>
          <p class="rs-ligne-info"><span>Ligne la moins favorisée</span><b>${esc(min.line_id.replace(/Poste/g, "P"))} · ×${min.factor.toLocaleString("fr-FR")}</b></p>
          ${exposed.length ? `<ul class="rs-contraintes">${exposed.map((x) => `<li class="meteo" data-line="${esc(x.line_id)}"><i>${x.risks.includes("orage") ? "⚡" : "≋"}</i>${esc(x.line_id)} — ${x.risks.map((r) => RISQUES[r]).join(", ")}</li>`).join("")}</ul>` : `<div class="rs-vide ok">✓ Aucune ligne exposée</div>`}
          <p class="rs-sous">Jours suivants</p>
          <div class="rs-meteo-jours">${m.next.map((d) => `<div title="${d.storm} ligne(s) sous orage, ${d.wind} en rafales"><span class="j">${jour(d.day)}</span><span class="r ${d.storm ? "orage" : d.wind ? "vent" : ""}">${d.storm ? "⚡ " + d.storm : d.wind ? "≋ " + d.wind : "—"}</span><span class="f">×${d.factor.toLocaleString("fr-FR")}</span></div>`).join("")}</div>
          <p class="rs-src">${esc(m.source)}</p></div>`;
      el.querySelector("#off").onchange = () => { S.meteoOn = false; S.tab = "contraintes"; draw(); };
      el.querySelectorAll("li[data-line]").forEach((li) => (li.onclick = () => choisir({ type: "line", id: li.dataset.line })));
    }

    // Frise de risque : une barre par jour (lignes ouvertes), rouge si un poste est isolé ; conflits en violet.
    let friseCache = {};
    function frise() {
      const period = ctx.t < "2026" ? "historical" : "forecast";
      const pts = (friseCache[period] ||= api.frise(period));
      const conflits = period === "forecast" ? api.conflicts() : [];
      const [a, b] = api.periods()[period], ms0 = time.toMs(a), ms1 = time.toMs(b), Wd = 1000, H = 54;
      const x = (t) => ((time.toMs(t) - ms0) / (ms1 - ms0)) * Wd;
      const max = Math.max(4, ...pts.map((p) => p.open)), bw = Wd / pts.length;
      $("#frise").innerHTML = `<div class="rs-frise-tete"><b>Frise de risque</b><span>lignes ouvertes par jour · <i class="k-r"></i> jour avec poste isolé${conflits.length ? ` · <i class="k-c"></i> conflit de travaux` : ""}</span><span class="rs-frise-info" id="frise-info"></span></div>
        <svg viewBox="0 0 ${Wd} ${H}" preserveAspectRatio="none">
          <rect x="0" y="0" width="${Wd}" height="${H}" fill="${period === "historical" ? "#F3F5FA" : "#FFF6F1"}"/>
          ${conflits.map((c) => `<rect x="${x(c.start)}" y="0" width="${Math.max(2, x(c.end) - x(c.start))}" height="${H}" fill="#7A4FC8" opacity=".16"/>`).join("")}
          ${pts.map((p, i) => { const h = (p.open / max) * (H - 14); return `<rect x="${i * bw}" y="${H - 4 - h}" width="${Math.max(1, bw - 0.6)}" height="${h}" fill="${p.isolated ? "#D92D20" : "#9DB6E4"}"/>`; }).join("")}
          <line x1="${x(ctx.t)}" x2="${x(ctx.t)}" y1="0" y2="${H}" stroke="#FE5815" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
        </svg>
        <div class="rs-frise-axe"><span>${esc(time.short(a))}</span><span class="bascule" style="left:50%">${period === "historical" ? "historique 2025" : "prévisionnel 2027"}</span><span>${esc(time.short(b))}</span></div>`;
      const svg = $("#frise svg");
      const at = (e) => { const r = svg.getBoundingClientRect(); return Math.min(pts.length - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * pts.length))); };
      svg.onclick = (e) => { const p = pts[at(e)]; ctx.t = p.t; bar.set(p.t); refresh(); };
      svg.onmousemove = (e) => { const p = pts[at(e)]; $("#frise-info").textContent = `${time.short(p.t).replace(/ \d+h$/, "")} — ${p.open} ouverte(s)${p.isolated ? `, ${p.isolated} poste(s) isolé(s)` : ""}`; };
      svg.onmouseleave = () => { $("#frise-info").textContent = ""; };
    }

    refresh();
    return () => { bar.destroy(); document.removeEventListener("keydown", onZoomKey); };
  };
})(window.HTB);
