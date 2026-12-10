// Petits composants partagés par les pages : barre du temps, légende, menus.
window.HTB = window.HTB || {};
(function (HTB) {
  const { time, esc } = HTB;

  // Icônes au trait (24 × 24), une seule famille pour toute l'interface.
  const ICONS = {
    "chevron-left": "M15 18l-6-6 6-6",
    "chevron-right": "M9 18l6-6-6-6",
    "chevrons-left": "M11 17l-5-5 5-5M18 17l-5-5 5-5",
    "chevrons-right": "M13 17l5-5-5-5M6 17l5-5-5-5",
    "chevron-down": "M6 9l6 6 6-6",
    "chevron-up": "M18 15l-6-6-6 6",
    play: "M7 4.5v15l12-7.5z",
    pause: "M8 5v14M16 5v14",
    swap: "M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7",
    plus: "M12 5v14M5 12h14",
    minus: "M5 12h14",
    fit: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5",
    target: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v4M12 18v4M2 12h4M18 12h4",
    panel: "M4 5h16v14H4zM9 5v14",
    cloud: "M7 18a4 4 0 0 1-.6-7.96A6 6 0 0 1 18 9.5a4.25 4.25 0 0 1-.5 8.5H7z",
    layers: "M12 3l9 5-9 5-9-5 9-5zM3 13l9 5 9-5M3 17.5l9 5 9-5",
    download: "M12 4v11M7 10l5 5 5-5M5 20h14",
    upload: "M12 20V9M7 14l5-5 5 5M5 4h14",
    sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4",
    moon: "M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z",
    isolated: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM5.6 5.6l12.8 12.8",
    warning: "M12 3.5L2.5 20h19L12 3.5zM12 10v4.5M12 17.5v.01",
    check: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 12.5l2.7 2.7L16 10",
    zap: "M13 2.5L4.5 13.5H12l-1 8 8.5-11H12l1-8z",
    wind: "M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8",
    thermo: "M12 3a2 2 0 0 0-2 2v9.3a4 4 0 1 0 4 0V5a2 2 0 0 0-2-2zM12 10v7",
    x: "M6 6l12 12M18 6L6 18",
    arrow: "M5 12h14M13 6l6 6-6 6",
    info: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5M12 8v.01",
    search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
    station: "M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10z",
    line: "M4 18L20 6M4 18a1.5 1.5 0 1 0 0 .01M20 6a1.5 1.5 0 1 0 0 .01",
    database: "M12 3c4.4 0 8 1.3 8 3s-3.6 3-8 3-8-1.3-8-3 3.6-3 8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    plug: "M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0V7zM12 17v5",
    calendar: "M7 3v3M17 3v3M4 8h16M5 5h14a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z",
  };
  const FILLED = new Set(["play", "zap"]);
  HTB.icon = (name, size = 16, cls = "") =>
    `<svg class="ic ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" ${FILLED.has(name) ? 'fill="currentColor" stroke="none"' : 'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"'}><path d="${ICONS[name] || ""}"/></svg>`;
  const ic = HTB.icon;


  /**
   * Barre du temps : régime (historique 2025 / prévisionnel 2027), navigation heure et jour, saisie,
   * lecture animée. `onChange(t)` reçoit chaque nouvel instant. Raccourcis si `keys` : ← → (heure),
   * Maj + ← → (jour), espace (lecture).
   */
  HTB.timeBar = function (el, { t, onChange, compact = false, keys = false, speedHours = 1 }) {
    const periods = HTB.api.periods();
    const periodOf = (x) => (x < "2026" ? "historical" : "forecast");
    let cur = t, timer = null;
    const clamp = (x) => { const [a, b] = periods[periodOf(x)]; return time.clamp(time.floorHour(x), a, b); };
    el.classList.add("rs-temps");
    if (compact) el.classList.add("compact");
    el.innerHTML = `<span class="rs-regime"></span>
      <div class="rs-nav">
        <button data-h="-24" title="Jour précédent (Maj + ←)" aria-label="Jour précédent">«</button>
        <button data-h="-1" title="Heure précédente (←)" aria-label="Heure précédente">‹</button>
        <input type="datetime-local" step="3600" aria-label="Date et heure">
        <button data-h="1" title="Heure suivante (→)" aria-label="Heure suivante">›</button>
        <button data-h="24" title="Jour suivant (Maj + →)" aria-label="Jour suivant">»</button>
      </div>
      ${compact ? "" : `<button class="rs-lire" title="Lecture animée (espace)" aria-pressed="false">▶</button>
      <button class="rs-maintenant" title="Changer de période"></button>
      <span class="rs-libelle-t"></span>`}`;
    const input = el.querySelector("input");
    const render = () => {
      const p = periodOf(cur);
      const reg = el.querySelector(".rs-regime");
      reg.className = `rs-regime ${p === "historical" ? "hist" : "prev"}`;
      reg.textContent = p === "historical" ? "Historique" : "Prévisionnel";
      reg.title = p === "historical" ? "État lu dans l'historique 2025" : "État issu du programme prévisionnel 2027";
      input.value = time.toInput(cur);
      input.min = time.toInput(periods[p][0]);
      input.max = time.toInput(periods[p][1]);
      const m = el.querySelector(".rs-maintenant");
      if (m) m.textContent = p === "historical" ? "Prévisionnel 2027 →" : "← Historique 2025";
      const lab = el.querySelector(".rs-libelle-t");
      if (lab) { lab.textContent = time.label(cur); lab.title = time.label(cur); }
    };
    const set = (x, notify = true) => { cur = clamp(x); render(); if (notify) onChange(cur); };
    el.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.h) set(time.addHours(cur, +b.dataset.h));
      if (b.classList.contains("rs-maintenant")) set(periodOf(cur) === "historical" ? "2027-03-02T10:00:00" : "2025-03-11T10:00:00");
      if (b.classList.contains("rs-lire")) play();
    });
    input.addEventListener("change", () => input.value && set(time.fromInput(input.value)));
    function play() {
      if (timer) { clearInterval(timer); timer = null; }
      else timer = setInterval(() => {
        const next = time.addHours(cur, speedHours);
        if (next > periods[periodOf(cur)][1]) return play();
        set(next);
      }, 700);
      const b = el.querySelector(".rs-lire");
      if (b) { b.textContent = timer ? "❚❚" : "▶"; b.classList.toggle("on", !!timer); b.setAttribute("aria-pressed", String(!!timer)); }
    }
    const onKey = (e) => {
      if (!keys || !el.isConnected || e.target.closest?.("input, textarea, select")) return;
      if (e.key === "ArrowRight") { e.preventDefault(); set(time.addHours(cur, e.shiftKey ? 24 : 1)); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); set(time.addHours(cur, e.shiftKey ? -24 : -1)); }
      else if (e.key === " ") { e.preventDefault(); play(); }
    };
    document.addEventListener("keydown", onKey);
    render();
    return {
      set: (x) => set(x, false),
      get: () => cur,
      destroy: () => { if (timer) clearInterval(timer); document.removeEventListener("keydown", onKey); },
    };
  };

  /**
   * Curseur de l'année : un glisser couvre toute la période de l'instant affiché (historique 2025 ou
   * prévisionnel 2027), heure par heure, au clavier aussi. Au-dessus, un repère par épisode de coupure
   * (largeur = durée), rouge quand des postes sont isolés à ce moment ; un clic y amène.
   * `onPick(t)` reçoit l'instant choisi ; `set(t)` suit les autres commandes sans le notifier.
   */
  HTB.timeSlider = function (el, { onPick, lineLabel = (x) => x, stationName = (x) => x }) {
    const periods = HTB.api.periods();
    const HOUR = 3600000, MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
    const cache = {};
    let period = null, cur = null, start = 0, span = 1;
    el.classList.add("rs-curseur");
    const cfg = HTB.CONFIG || HTB.DEMO_CONFIG; // couleurs de config.yaml : ligne consignée, poste isolé
    el.style.setProperty("--coupure", cfg.line_states.out_of_service.color);
    el.style.setProperty("--isole", cfg.n1.isolated_station.color);
    el.innerHTML = `<div class="rs-reperes" role="list" aria-label="Coupures de la période"></div>
      <input type="range" min="0" step="1" aria-label="Curseur de date et heure">
      <div class="rs-curseur-mois" aria-hidden="true"></div>
      <p class="rs-curseur-legende"><span><i class="c"></i> coupure de ligne</span><span><i class="g"></i> postes isolés</span><output></output></p>`;
    const range = el.querySelector("input"), reperes = el.querySelector(".rs-reperes"), out = el.querySelector("output");
    const at = (i) => time.fromMs(start + i * HOUR);
    const pct = (t) => Math.max(0, Math.min(100, ((time.toMs(t) - start) / (span * HOUR)) * 100));
    const show = (t) => { out.textContent = time.label(t); range.setAttribute("aria-valuetext", time.label(t)); };
    async function load(p) {
      period = p;
      const [a, b] = periods[p];
      start = time.toMs(a); span = Math.round((time.toMs(b) - start) / HOUR);
      range.max = String(span);
      const mois = [];
      for (let m = 0; m < 12; m++) {
        const t = `${a.slice(0, 4)}-${String(m + 1).padStart(2, "0")}-01T00:00:00`;
        if (t >= a && t <= b) mois.push(`<span style="left:${pct(t)}%">${MOIS[m]}</span>`);
      }
      el.querySelector(".rs-curseur-mois").innerHTML = mois.join("");
      reperes.innerHTML = "";
      const events = await (cache[p] ||= HTB.api.events(p).catch(() => []));
      if (period !== p) return;
      reperes.innerHTML = events.map((e) => {
        const end = e.end || b, left = pct(e.start), width = Math.max(0.25, pct(time.addHours(end, 1)) - left);
        const iso = e.isolated_stations || [];
        const titre = `${lineLabel(e.line_id)} : coupée du ${time.label(e.start)} au ${time.label(end)}${iso.length ? ` · postes isolés : ${iso.map(stationName).join(", ")}` : ""}`;
        return `<button type="button" role="listitem" class="rs-repere${iso.length ? " grave" : ""}" style="left:${left}%;width:${width}%" data-t="${esc(e.start)}" title="${esc(titre)}" aria-label="${esc(titre)}"></button>`;
      }).join("");
    }
    reperes.addEventListener("click", (e) => { const b = e.target.closest("[data-t]"); if (b) onPick(b.dataset.t); });
    range.addEventListener("input", () => show(at(+range.value)));
    range.addEventListener("change", () => onPick(at(+range.value)));
    return {
      set(t) {
        cur = t;
        const p = t < "2026" ? "historical" : "forecast";
        if (p !== period) load(p);
        range.value = String(Math.round((time.toMs(t) - start) / HOUR));
        show(t);
      },
      get: () => cur,
    };
  };

  /** Légende des états des lignes (couleurs et traits de la configuration). */
  HTB.legendHtml = function (config, extra = []) {
    const line = (c, label, dash) => `<span><svg width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="${c}" stroke-width="3" ${dash ? `stroke-dasharray="${dash}"` : ""}/></svg>${esc(label)}</span>`;
    return `<div class="rs-legende">${Object.values(config.line_states).map((s) => line(s.color, s.label, s.dash)).join("")}
      <span><svg width="12" height="12"><circle cx="6" cy="6" r="5" fill="${config.stations.color}"/></svg>Poste</span>
      <span><svg width="26" height="10"><line x1="1" y1="5" x2="25" y2="5" stroke="${config.n1.critical_line.color}" stroke-opacity=".45" stroke-width="9" stroke-linecap="round"/></svg>${esc(config.n1.critical_line.label)}</span>
      <span><svg width="16" height="16"><circle cx="8" cy="8" r="6" fill="none" stroke="${config.n1.isolated_station.color}" stroke-width="2.5"/></svg>${esc(config.n1.isolated_station.label)}</span>
      ${extra.join("")}</div>`;
  };

  /** Ferme les menus déroulants ouverts quand on clique ailleurs. */
  document.addEventListener("mousedown", (e) => {
    document.querySelectorAll(".rs-menu").forEach((m) => { if (!m.parentElement.contains(e.target)) m.hidden = true; });
  });
})(window.HTB);
