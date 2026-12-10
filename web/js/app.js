// L'interface : vue « Réseau à l'instant » (état, couches, popups, consignation virtuelle, N-1, exports,
// animation) et vue « Comparaison » (différence entre deux instants).
(async function (HTB) {
  const { api, time, esc } = HTB;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];

  const [config, network] = await Promise.all([api.config(), api.network()]);
  const PERIODS = (HTB.DEMO && HTB.DEMO.periods) || { historical: ["2025-01-01T00:00:00", "2025-12-31T23:00:00"], forecast: ["2027-01-01T00:00:00", "2027-12-31T23:00:00"] };
  const START = { historical: "2025-03-11T10:00:00", forecast: "2027-03-02T10:00:00" };

  const S = {
    source: "historical",
    t: START.historical,
    layers: new Set(config.layers.filter((l) => l.visible).map((l) => l.id)),
    virtualMode: false,
    virtual: [],
    selection: null,
    ptab: "open",
    state: null,
    n1: null,
    playing: null,
  };

  $("#mode").textContent = api.mode === "api" ? "Mode API" : "Mode démo · données fictives";
  $("#mode").classList.toggle("demo", api.mode !== "api");

  // ── Carte de la vue réseau ──────────────────────────────────────────────
  const map = new HTB.NetworkMap($("#map"), { config, network, onSelect: select });

  function legend(el, entries) {
    el.innerHTML = entries.map(([color, label, dash]) => `<span><svg width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="${color}" stroke-width="3" ${dash ? `stroke-dasharray="${dash}"` : ""}/></svg>${esc(label)}</span>`).join("");
  }
  legend($("#legend"), [
    ...Object.values(config.line_states).map((s) => [s.color, s.label, s.dash]),
    [config.n1.critical_line.color, config.n1.critical_line.label, "1 0"],
  ]);
  $("#legend").insertAdjacentHTML("beforeend", `<span><svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="none" stroke="${config.n1.isolated_station.color}" stroke-width="2"/></svg>${esc(config.n1.isolated_station.label)}</span>`);

  $("#layers-menu").innerHTML = config.layers.map((l) => `<label><input type="checkbox" value="${l.id}" ${S.layers.has(l.id) ? "checked" : ""}> ${esc(l.label)}</label>`).join("");
  $("#layers-btn").onclick = () => { const m = $("#layers-menu"); m.hidden = !m.hidden; $("#layers-btn").setAttribute("aria-expanded", String(!m.hidden)); };
  $("#layers-menu").onchange = (e) => { e.target.checked ? S.layers.add(e.target.value) : S.layers.delete(e.target.value); draw(); };

  // ── Instant et source ───────────────────────────────────────────────────
  function setT(t) {
    const [min, max] = PERIODS[S.source];
    S.t = time.clamp(time.floorHour(t), min, max);
    refresh();
  }
  function setSource(src) {
    S.source = src;
    $$("#source button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.source === src)));
    const [min, max] = PERIODS[src];
    Object.assign($("#instant"), { min: time.toInput(min), max: time.toInput(max) });
    S.virtual = [];
    setT(START[src]);
  }
  $("#source").onclick = (e) => e.target.dataset.source && setSource(e.target.dataset.source);
  $$("[data-step]").forEach((b) => (b.onclick = () => setT(time.addHours(S.t, +b.dataset.step))));
  $("#instant").onchange = (e) => e.target.value && setT(time.fromInput(e.target.value));

  function togglePlay() {
    if (S.playing) { clearInterval(S.playing); S.playing = null; }
    else S.playing = setInterval(() => {
      const next = time.addHours(S.t, +$("#speed").value);
      if (next > PERIODS[S.source][1]) return togglePlay();
      setT(next);
    }, 700);
    $("#play").textContent = S.playing ? "❚❚" : "▶";
    $("#play").setAttribute("aria-pressed", String(!!S.playing));
  }
  $("#play").onclick = togglePlay;

  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input,select,textarea") || $("#view-network").hidden) return;
    if (e.key === "ArrowRight") { e.preventDefault(); setT(time.addHours(S.t, e.shiftKey ? 24 : 1)); }
    if (e.key === "ArrowLeft") { e.preventDefault(); setT(time.addHours(S.t, e.shiftKey ? -24 : -1)); }
    if (e.key === " ") { e.preventDefault(); togglePlay(); }
    if (e.key === "Escape") closePopup();
  });

  // ── Consignation virtuelle ──────────────────────────────────────────────
  $("#virtual").onclick = () => {
    S.virtualMode = !S.virtualMode;
    if (!S.virtualMode) S.virtual = [];
    $("#virtual").setAttribute("aria-pressed", String(S.virtualMode));
    S.ptab = S.virtualMode ? "n1" : S.ptab;
    refresh();
  };
  function toggleVirtual(id) {
    S.virtual = S.virtual.includes(id) ? S.virtual.filter((x) => x !== id) : [...S.virtual, id];
    refresh();
  }

  // ── Données de l'instant ────────────────────────────────────────────────
  // Numéro de la dernière demande : une réponse arrivée après une demande plus récente
  // (changement rapide de date ou de source, animation) est ignorée, pour ne jamais
  // afficher l'état d'une autre date que celle affichée.
  let refreshSeq = 0;
  async function refresh() {
    const seq = ++refreshSeq;
    $("#instant").value = time.toInput(S.t);
    $("#when").textContent = time.label(S.t);
    const [state, n1] = await Promise.all([api.state(S.t), api.n1(S.t, S.virtual)]);
    if (seq !== refreshSeq) return;
    S.state = state;
    S.n1 = n1;
    draw();
  }

  const lineState = (id) => (S.virtual.includes(id) ? "virtual_outage" : S.state.lines.find((l) => (l.id || l.line_id) === id)?.state || "unknown");
  const isOpen = (id) => ["out_of_service", "degraded", "virtual_outage"].includes(lineState(id));

  function draw() {
    if (!S.state) return;
    map.update({ state: S.state, layers: S.layers, n1: S.n1, virtual: S.virtual, selection: S.selection, transits: (id) => (S.source === "historical" ? api.transit(id, S.t) : null) });
    const open = S.state.lines.filter((l) => l.state !== "energized" && l.state !== "unknown").length + S.virtual.length;
    const iso = S.n1.isolated_stations.length;
    $("#kpis").innerHTML = `<span class="chip ${S.source}">${S.source === "historical" ? "Historique" : "Prévisionnel"}</span>
      <span class="chip"><b>${open}</b> ligne${open > 1 ? "s" : ""} ouverte${open > 1 ? "s" : ""}</span>
      <span class="chip ${iso ? "alert" : ""}"><b>${iso}</b> poste${iso > 1 ? "s" : ""} isolé${iso > 1 ? "s" : ""}</span>
      <span class="chip ${S.n1.risks.length ? "warn" : ""}"><b>${S.n1.risks.length}</b> ligne${S.n1.risks.length > 1 ? "s" : ""} critique${S.n1.risks.length > 1 ? "s" : ""} (N-1)</span>`;
    $("#virtual-banner").hidden = !S.virtualMode;
    $("#virtual-banner").innerHTML = S.virtual.length
      ? `<b>Consignation virtuelle</b> ${S.virtual.map(esc).join(", ")} <button id="virtual-reset">Tout annuler</button>`
      : `<b>Consignation virtuelle</b> cliquez sur une ligne pour la consigner`;
    $("#virtual-reset")?.addEventListener("click", () => { S.virtual = []; refresh(); });
    $("#count-open").textContent = open || "";
    $("#count-n1").textContent = S.n1.risks.length || "";
    panel();
  }

  // ── Sélection, popups ───────────────────────────────────────────────────
  async function select(sel, at) {
    if (!sel) { S.selection = null; closePopup(); return draw(); }
    if (sel.type === "line" && S.virtualMode && !["out_of_service"].includes(S.state.lines.find((l) => l.id === sel.id)?.state)) {
      toggleVirtual(sel.id);
    }
    S.selection = sel;
    S.ptab = "detail";
    draw();
    if (sel.type === "line" && isOpen(sel.id)) openPopup(sel.id, at);
    else closePopup();
  }

  async function constraintsHtml(id) {
    const r = await api.constraints(id);
    const list = r.constraints || [];
    return list.length ? `<ol class="constraints">${list.map((c) => `<li>${esc(c.text)}</li>`).join("")}</ol>` : `<p class="muted">Aucune contrainte enregistrée.</p>`;
  }

  async function openPopup(id, at) {
    const l = network.lines.find((x) => x.id === id);
    const st = S.state.lines.find((x) => (x.id || x.line_id) === id) || {};
    const key = lineState(id);
    const style = config.line_states[key];
    const ctx = { network, state: S.state, config, virtual: S.virtual };
    const p = $("#popup");
    p.innerHTML = `<div class="popup-head"><div><span class="kicker">Ligne ouverte</span><h3>${esc(l.name || id)}</h3></div><button class="close" aria-label="Fermer">×</button></div>
      <span class="badge" style="background:${style.color}">${esc(style.label)}</span>
      ${st.start ? `<p class="muted">Du ${esc(time.label(st.start))} au ${st.end ? esc(time.label(st.end)) : "—"} ${st.record_id ? `· ${esc(st.record_id)}` : ""}</p>` : ""}
      ${st.note ? `<p class="muted">${esc(st.note)}</p>` : ""}
      <h4>Contraintes</h4><div id="popup-constraints"><p class="muted">Chargement…</p></div>
      <h4>Postes concernés</h4><div class="subs">${HTB.substationSvg(l.from, ctx)}${HTB.substationSvg(l.to, ctx)}</div>`;
    p.hidden = false;
    const box = $("#map").getBoundingClientRect();
    const x = at ? Math.min(at.x + 14, box.width - 430) : 16, y = at ? Math.max(12, Math.min(at.y - 40, box.height - p.offsetHeight - 12)) : 60;
    Object.assign(p.style, { left: `${Math.max(12, x)}px`, top: `${y}px` });
    p.querySelector(".close").onclick = closePopup;
    const seq = ++popupSeq;
    const html = await constraintsHtml(id);
    if (seq === popupSeq) $("#popup-constraints").innerHTML = html;
  }
  let popupSeq = 0;
  function closePopup() { $("#popup").hidden = true; }

  // ── Panneau latéral ─────────────────────────────────────────────────────
  $$(".ptabs button").forEach((b) => (b.onclick = () => { S.ptab = b.dataset.ptab; panel(); }));

  function panel() {
    $$(".ptabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.ptab === S.ptab)));
    const el = $("#panel");
    if (S.ptab === "open") {
      const open = [
        ...S.state.lines.filter((l) => l.state !== "energized" && l.state !== "unknown"),
        ...S.virtual.map((id) => ({ id, state: "virtual_outage" })),
      ];
      el.innerHTML = open.length
        ? `<ul class="list">${open.map((l) => `<li data-id="${esc(l.id)}"><i style="background:${config.line_states[l.state].color}"></i><div><b>${esc(l.id)}</b><span>${esc(config.line_states[l.state].label)}${l.end ? ` · jusqu'au ${esc(time.short(l.end))}` : ""}</span></div></li>`).join("")}</ul>`
        : `<div class="empty ok">Toutes les lignes sont sous tension</div>`;
      el.querySelectorAll("li").forEach((li) => (li.onclick = () => select({ type: "line", id: li.dataset.id })));
    } else if (S.ptab === "n1") {
      const iso = S.n1.isolated_stations;
      el.innerHTML = `${iso.length ? `<div class="alert-box"><b>${iso.length} poste${iso.length > 1 ? "s" : ""} isolé${iso.length > 1 ? "s" : ""}</b><span>${iso.map(esc).join(", ")}</span></div>` : ""}
        <p class="hint">Lignes dont la perte isolerait des postes, compte tenu des lignes déjà ouvertes${S.virtual.length ? " et consignées virtuellement" : ""}.</p>
        ${S.n1.risks.length ? `<ul class="list">${S.n1.risks.map((r) => `<li data-id="${esc(r.line_id)}"><i style="background:${config.n1.critical_line.color}"></i><div><b>${esc(r.line_id)}</b><span>isolerait ${r.isolated_stations.map(esc).join(", ")}</span></div></li>`).join("")}</ul>` : `<div class="empty ok">Aucun risque N-1</div>`}`;
      el.querySelectorAll("li").forEach((li) => (li.onclick = () => select({ type: "line", id: li.dataset.id })));
    } else {
      detail(el);
    }
  }

  function detail(el) {
    const sel = S.selection;
    if (!sel) { el.innerHTML = `<div class="empty">Cliquez sur une ligne ou un poste</div>`; return; }
    if (sel.type === "line") {
      const l = network.lines.find((x) => x.id === sel.id);
      const key = lineState(sel.id);
      const style = config.line_states[key];
      const tr = S.source === "historical" ? api.transit(sel.id, S.t) : null;
      const risk = S.n1.risks.find((r) => r.line_id === sel.id);
      const canVirtual = S.state.lines.find((x) => x.id === sel.id)?.state !== "out_of_service";
      el.innerHTML = `<span class="kicker">Ligne</span><h3>${esc(l.name || l.id)}</h3>
        <span class="badge" style="background:${style.color}">${esc(style.label)}</span>
        <dl><dt>Extrémités</dt><dd>${esc(l.from)} — ${esc(l.to)}</dd><dt>Circuit</dt><dd>${esc(l.circuit || "unique")}</dd>
        ${tr != null ? `<dt>Transit moyen</dt><dd>${tr.toLocaleString("fr-FR")} ${esc(config.units.power)}</dd>` : ""}</dl>
        ${risk ? `<div class="alert-box warn"><b>Ligne critique (N-1)</b><span>Sa perte isolerait ${risk.isolated_stations.map(esc).join(", ")}</span></div>` : ""}
        ${canVirtual ? `<button class="wide" id="toggle-virtual">${S.virtual.includes(sel.id) ? "Annuler la consignation virtuelle" : "Consigner virtuellement"}</button>` : ""}
        <h4>Contraintes</h4><div id="detail-constraints"><p class="muted">Chargement…</p></div>`;
      $("#toggle-virtual")?.addEventListener("click", () => { if (!S.virtualMode) $("#virtual").click(); toggleVirtual(sel.id); });
      constraintsHtml(sel.id).then((h) => { const d = $("#detail-constraints"); if (d) d.innerHTML = h; });
    } else {
      const st = network.stations.find((x) => x.id === sel.id);
      const ant = HTB.antennaInfo(sel.id, S.t);
      const isolated = S.n1.isolated_stations.includes(sel.id);
      el.innerHTML = `<span class="kicker">Poste</span><h3>${esc(st.name)}</h3>
        ${isolated ? `<div class="alert-box"><b>Poste isolé</b><span>Plus aucune ligne sous tension ne le relie au réseau principal.</span></div>` : ""}
        ${ant && ant.load != null ? `<dl><dt>Charge de la semaine</dt><dd>${ant.load.toLocaleString("fr-FR")} ${esc(config.units.power)}</dd><dt>Reprise N-2 (${ant.season})</dt><dd>${ant.limit ?? "—"} ${esc(config.units.power)}</dd></dl>
          ${ant.limit != null && ant.load > ant.limit ? `<div class="alert-box warn"><b>Déficit de reprise</b><span>${(ant.load - ant.limit).toFixed(1)} ${esc(config.units.power)} au-delà de la limite</span></div>` : ""}` : ""}
        <h4>Sous-schéma</h4>${HTB.substationSvg(sel.id, { network, state: S.state, config, virtual: S.virtual })}`;
    }
  }

  // ── Exports ─────────────────────────────────────────────────────────────
  $("#export-svg").onclick = () => HTB.exportSvg(map, S.t);
  $("#export-word").onclick = async () => {
    const url = api.wordUrl(S.t);
    if (url) { location.href = url; return; }   // mode API : document de src/exports/word.py
    const open = S.state.lines.filter((l) => l.state !== "energized");
    const pairs = await Promise.all(open.map(async (l) => [l.id, (await api.constraints(l.id)).constraints || []]));
    HTB.exportWord({ map, t: S.t, state: S.state, config, n1: S.n1, constraintsByLine: Object.fromEntries(pairs) });
  };

  // ── Vue comparaison ─────────────────────────────────────────────────────
  const C = { t1: "2025-03-10T10:00:00", t2: "2025-03-17T10:00:00", map: null };
  legend($("#legend-diff"), [
    [config.diff.changed.color, `${config.diff.changed.label} (halo) — couleur de l'état en B :`],
    ...["energized", "out_of_service", "degraded"].map((k) => [config.line_states[k].color, config.line_states[k].label, config.line_states[k].dash]),
    ["#B9C3D6", "Inchangée"],
  ]);

  let compareSeq = 0;
  async function refreshCompare() {
    const seq = ++compareSeq;
    $("#t1").value = time.toInput(C.t1);
    $("#t2").value = time.toInput(C.t2);
    const [diff, after] = await Promise.all([api.diff(C.t1, C.t2), api.state(C.t2)]);
    if (seq !== compareSeq) return;
    C.map.update({ state: after, diff, layers: new Set(["lines", "stations", "station_names"]) });
    const n = diff.changes.length;
    $("#diff-summary").textContent = `${n} ligne${n > 1 ? "s" : ""} change${n > 1 ? "nt" : ""} d'état`;
    $("#diff-list").innerHTML = n
      ? `<ul class="list">${diff.changes.map((c) => {
          const a = config.line_states[c.before?.state || "unknown"], b = config.line_states[c.after?.state || "unknown"];
          return `<li data-id="${esc(c.line_id)}" title="Cliquer pour zoomer sur la ligne"><i style="background:${config.diff[c.change].color}"></i><div><b>${esc(c.line_id)}</b><span><em style="color:${a.color}">${esc(a.label)}</em> → <em style="color:${b.color}">${esc(b.label)}</em></span></div></li>`;
        }).join("")}</ul>`
      : `<div class="empty">Aucun changement entre A et B</div>`;
    $$("#diff-list li").forEach((li) => {
      li.onmouseenter = () => C.map.update({ focus: li.dataset.id });
      li.onmouseleave = () => C.map.update({ focus: null });
      li.onclick = () => C.map.focusLine(li.dataset.id);
    });
  }
  $("#t1").onchange = (e) => { C.t1 = time.fromInput(e.target.value); refreshCompare(); };
  $("#t2").onchange = (e) => { C.t2 = time.fromInput(e.target.value); refreshCompare(); };
  $("#swap").onclick = () => { [C.t1, C.t2] = [C.t2, C.t1]; refreshCompare(); };
  $("#shortcuts").onclick = (e) => { if (e.target.dataset.h) { C.t2 = time.addHours(C.t1, +e.target.dataset.h); refreshCompare(); } };

  // ── Onglets des vues ────────────────────────────────────────────────────
  $$(".tabs button").forEach((b) => (b.onclick = () => {
    $$(".tabs button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    $("#view-network").hidden = b.dataset.view !== "network";
    $("#view-compare").hidden = b.dataset.view !== "compare";
    if (b.dataset.view === "compare") {
      if (!C.map) C.map = new HTB.NetworkMap($("#map-compare"), { config, network });
      C.t1 = S.t;
      C.t2 = time.clamp(time.addHours(S.t, 168), ...PERIODS[S.source]);
      refreshCompare();
    }
  }));

  setSource("historical");
})(window.HTB);
