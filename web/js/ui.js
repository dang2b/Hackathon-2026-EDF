// Petits composants partagés par les pages : barre du temps, légende, menus.
window.HTB = window.HTB || {};
(function (HTB) {
  const { time, esc } = HTB;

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
