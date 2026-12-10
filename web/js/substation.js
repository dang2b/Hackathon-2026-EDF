// Sous-schéma d'un poste : jeu de barres, un départ par ligne raccordée (disjoncteur fermé ou ouvert,
// couleur de l'état), et, pour les postes en antenne, la charge de la semaine face à la limite de reprise.
// Le jeu de données ne décrit pas l'intérieur des postes : ce schéma est une représentation générique.
window.HTB = window.HTB || {};
(function (HTB) {
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  HTB.substationSvg = function (stationId, { network, state, config, virtual = [] }) {
    const lines = network.lines.filter((l) => l.from === stationId || l.to === stationId);
    const byLine = new Map((state?.lines || []).map((l) => [l.id || l.line_id, l]));
    const virt = new Set(virtual);
    const step = 78, w = Math.max(2, lines.length) * step + 40, h = 150;
    const x0 = (i) => 20 + w / 2 - 20 + (i - (lines.length - 1) / 2) * step;
    let s = `<svg class="substation" viewBox="0 0 ${w} ${h}" style="max-width:${w}px" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Sous-schéma du poste ${esc(stationId)}">`;
    s += `<rect width="${w}" height="${h}" fill="#fff"/><text x="10" y="16" font-size="11" font-weight="700" fill="#14213D">${esc(stationId)}</text>`;
    s += `<rect x="14" y="104" width="${w - 28}" height="6" rx="2" fill="#14213D"/><text x="${w - 14}" y="124" font-size="9" fill="#5B6785" text-anchor="end">jeu de barres</text>`;
    lines.forEach((l, i) => {
      const x = x0(i);
      const key = virt.has(l.id) ? "virtual_outage" : (byLine.get(l.id)?.state || "unknown");
      const st = config.line_states[key] || config.line_states.unknown;
      const open = key === "out_of_service" || key === "virtual_outage";
      const other = l.from === stationId ? l.to : l.from;
      s += `<line x1="${x}" y1="104" x2="${x}" y2="78" stroke="${st.color}" stroke-width="2.5"/>`;
      s += open
        ? `<rect x="${x - 7}" y="64" width="14" height="14" fill="#fff" stroke="${st.color}" stroke-width="2"/><line x1="${x - 4}" y1="75" x2="${x + 6}" y2="65" stroke="${st.color}" stroke-width="2"/>`
        : `<rect x="${x - 7}" y="64" width="14" height="14" fill="${st.color}"/>`;
      s += `<line x1="${x}" y1="64" x2="${x}" y2="40" stroke="${st.color}" stroke-width="2.5" ${open ? 'stroke-dasharray="4 3"' : ""}/>`;
      s += `<text x="${x}" y="33" font-size="9.5" font-weight="700" fill="#14213D" text-anchor="middle">→ ${esc(other)}${l.circuit ? " " + esc(l.circuit) : ""}</text>`;
      s += `<text x="${x + 10}" y="95" font-size="8.5" fill="#5B6785">${open ? "ouvert" : "fermé"}</text>`;
    });
    return s + "</svg>";
  };

  /** Charge de la semaine de t et limite de reprise N-2 (saison) d'un poste en antenne, ou null. */
  HTB.antennaInfo = function (stationId, t) {
    const a = HTB.api.antenna(stationId);
    if (!a) return null;
    const d = new Date(HTB.time.toMs(t));
    const week = Math.min(51, Math.floor((d - Date.UTC(d.getUTCFullYear(), 0, 1)) / (7 * 86400000)));
    const winter = [0, 1, 2, 9, 10, 11].includes(d.getUTCMonth());
    return { load: a.weekly_load[week], limit: winter ? a.winter_limit : a.summer_limit, season: winter ? "hiver" : "été" };
  };
})(window.HTB);
