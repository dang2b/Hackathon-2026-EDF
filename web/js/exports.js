// Exports du schéma : Word (document de la journée), PDF (impression du schéma), SVG et PNG.
// En mode API, le document Word est produit par src/exports/word.py (python-docx) via GET /export/word ;
// en mode démo, il est composé dans le navigateur au format MHTML, que Word ouvre directement.
window.HTB = window.HTB || {};
(function (HTB) {
  const esc = HTB.esc;
  const stamp = (t) => t.slice(0, 13).replace("T", "-") + "h";

  function download(content, name, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(content instanceof Blob ? content : new Blob([content], { type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  async function toPng(svgText) {
    const img = new Image();
    const url = URL.createObjectURL(new Blob([svgText], { type: "image/svg+xml" }));
    await new Promise((ok, ko) => { img.onload = ok; img.onerror = () => ko(new Error("rendu du schéma impossible")); img.src = url; });
    const c = document.createElement("canvas");
    c.width = img.naturalWidth || 1280;
    c.height = img.naturalHeight || 1600;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(img, 0, 0, c.width, c.height);
    URL.revokeObjectURL(url);
    return c;
  }

  /** Une ligne CSV (séparateur « ; », comme l'attend Excel en français). */
  const csvRow = (cells) => cells.map((c) => {
    const v = c == null ? "" : typeof c === "number" ? String(c).replace(".", ",") : String(c);
    return /[;"\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
  }).join(";");

  HTB.exports = {
    /**
     * Tableau de bord en CSV (mode démo ; l'API produit un classeur Excel) : une section par tableau,
     * séparées par une ligne vide. nom(id) et ligne(id) donnent les libellés affichés.
     */
    dashboardCsv(d, { nom, ligne, power = "MW" }) {
      const k = d.kpis, pct = (h) => Math.round((h / d.hours) * 1000) / 10;
      const sections = [
        [["Indicateur", "Valeur", "Unité"],
          ["Données", d.period === "historical" ? "Historique des consignations" : "Programme prévisionnel des travaux", ""],
          ["Début de la période", d.start.replace("T", " "), ""], ["Fin de la période (heure incluse)", d.end.replace("T", " "), ""],
          ["Durée de la période", d.hours, "h"], ["Coupures de lignes", k.episodes, ""], ["Durée moyenne d'une coupure", k.mean_episode_h, "h"],
          ["Heures-lignes coupées", k.line_hours_out, "h"], ["Au moins une ligne coupée", k.hours_with_outage, "h"],
          ["Au moins une ligne coupée (part du temps)", pct(k.hours_with_outage), "%"], ["Au moins un poste isolé", k.hours_with_isolation, "h"],
          ["Au moins un poste isolé (part du temps)", pct(k.hours_with_isolation), "%"], ["Postes isolés au moins une fois", k.stations_isolated, ""],
          ["Coupures simultanées (max.)", k.max_simultaneous, ""], ["Premier instant du maximum", (k.max_simultaneous_at || "").replace("T", " "), ""],
          ["Lignes critiques en moyenne", k.mean_critical_lines, ""]],
        [["Mois", "Heures avec une ligne coupée", "Heures avec un poste isolé", "Coupures commencées", "Heures-lignes coupées"],
          ...d.monthly.map((m) => [m.month, m.hours_with_outage, m.hours_with_isolation, m.episodes, m.line_hours_out])],
        [["Ligne", "Identifiant", "Coupures", "Heures coupée", "Plus longue (h)", "Début de la plus longue"],
          ...d.lines.map((x) => [ligne(x.line_id), x.line_id, x.episodes, x.hours, x.longest_h, (x.longest_start || "").replace("T", " ")])],
        [["Poste isolé", "Identifiant", "Fois isolé", "Heures isolé"], ...d.stations.map((x) => [nom(x.station), x.station, x.times_isolated, x.hours_isolated])],
        [["Ligne critique", "Identifiant", "Heures critique", "Part du temps (%)"],
          ...d.critical_lines.map((x) => [ligne(x.line_id), x.line_id, x.hours_critical, pct(x.hours_critical)])],
        [["Reprise N-2 : poste", "Identifiant", "Semaines en déficit", "Semaines étudiées", `Déficit max. (${power})`, "Semaine du max."],
          ...d.backup.map((x) => [nom(x.station), x.station, x.weeks_deficit, d.weeks, x.max_deficit_mw, x.week_of_max])],
      ];
      const csv = "\ufeff" + sections.map((rows) => rows.map(csvRow).join("\r\n")).join("\r\n\r\n") + "\r\n";
      download(new Blob([csv], { type: "text/csv;charset=utf-8" }), `tableau-de-bord-${d.start.slice(0, 10)}-au-${d.end.slice(0, 10)}.csv`);
    },

    svg(map, t) { download(map.exportSvg(`Réseau HTB Corse — ${HTB.time.label(t)}`), `reseau-htb-${stamp(t)}.svg`, "image/svg+xml"); },

    async png(map, t) {
      const c = await toPng(map.exportSvg("Réseau HTB Corse"));
      c.toBlob((b) => download(b, `reseau-htb-${stamp(t)}.png`));
    },

    /** PDF par la boîte d'impression du navigateur (« Enregistrer au format PDF ») : le schéma reste vectoriel. */
    pdf(map, t) {
      const w = window.open("", "_blank");
      if (!w) throw new Error("fenêtre d'impression bloquée par le navigateur");
      w.document.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Réseau HTB Corse — ${esc(HTB.time.label(t))}</title>
        <style>@page{size:A4 portrait;margin:12mm} body{font-family:Arial,sans-serif;color:#0B1533;margin:0} h1{font-size:16pt;color:#001A70;margin:0 0 2mm} p{margin:0 0 4mm;color:#4A5578;font-size:10pt} svg{width:100%;height:auto;max-height:245mm}</style></head>
        <body><h1>Réseau HTB Corse</h1><p>${esc(HTB.time.label(t))} · données de démonstration (contraintes fictives)</p>${map.exportSvg("Réseau HTB Corse").replace(/^<\?xml[^>]*>\s*/, "")}</body></html>`);
      w.document.close();
      w.focus();
      setTimeout(() => w.print(), 300);
    },

    /** Document Word (MHTML) : schéma, lignes ouvertes et leurs contraintes, risques N-1, météo. */
    async word({ map, t, state, config, n1, meteo, constraintsByLine, virtual = [], projet = null }) {
      const url = HTB.api.wordUrl(t, virtual, projet);
      if (url) { location.href = url; return; }   // mode API : document de src/exports/word.py
      const c = await toPng(map.exportSvg("Réseau HTB Corse"));
      const png = c.toDataURL("image/png").split(",")[1];
      const width = 560, height = Math.round((width * c.height) / c.width);
      const ls = config.line_states;
      const open = state.lines.filter((l) => l.state !== "energized");
      const rows = open.map((l) => `<tr><td>${esc(l.id)}</td><td>${esc(ls[l.state]?.label || l.state)}</td><td>${esc(l.record_id || "")}</td><td>${(constraintsByLine[l.id] || []).map((x) => esc(x.text)).join("<br>")}</td></tr>`).join("");
      const risks = (n1?.risks || []).slice(0, 15).map((r) => `<tr><td>${esc(r.line_id)}</td><td>${esc(r.isolated_stations.join(", "))}</td></tr>`).join("");
      const exposed = (meteo?.lines || []).filter((m) => m.risks.length).map((m) => `<tr><td>${esc(m.line_id)}</td><td>${esc(m.risks.join(", ").replace("vent_fort", "vent fort"))}</td><td>${m.temperature} °C</td><td>${m.gust} km/h</td></tr>`).join("");
      const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8">
<style>body{font-family:Arial;font-size:10.5pt;color:#0B1533} h1{font-size:18pt;color:#001A70} h2{font-size:13pt;color:#001A70;margin-top:16pt}
table{border-collapse:collapse;width:100%} th{background:#001A70;color:#fff;text-align:left} td,th{border:1px solid #C9D2E3;padding:4pt;font-size:9.5pt;vertical-align:top}</style></head>
<body><h1>Réseau HTB Corse — situation du ${esc(HTB.time.label(t))}</h1>
<p>État ${state.source === "historical" ? "historique" : "prévisionnel"} · ${open.length} ligne(s) hors état normal · ${(n1?.isolated_stations || []).length} poste(s) isolé(s) · ${(n1?.risks || []).length} ligne(s) critique(s) N-1.</p>
<h2>Schéma du réseau</h2><p><img src="schema.png" width="${width}" height="${height}"></p>
<h2>Lignes ouvertes et contraintes</h2>${open.length ? `<table><tr><th>Ligne</th><th>État</th><th>Référence</th><th>Contraintes</th></tr>${rows}</table>` : "<p>Toutes les lignes sont sous tension.</p>"}
<h2>Risques N-1</h2>${risks ? `<table><tr><th>Si cette ligne tombe</th><th>Postes isolés</th></tr>${risks}</table>` : "<p>Aucune ligne dont la perte isolerait un poste.</p>"}
${meteo?.available ? `<h2>Météo du réseau</h2>${exposed ? `<table><tr><th>Ligne</th><th>Risque</th><th>Air</th><th>Rafales</th></tr>${exposed}</table>` : "<p>Aucune ligne exposée.</p>"}` : ""}
<p style="color:#7C86A6;font-size:8.5pt">Données de démonstration (contraintes fictives). Prototype pédagogique.</p></body></html>`;
      const b = "----=_HTB_" + Date.now();
      const mhtml = `MIME-Version: 1.0\r\nContent-Type: multipart/related; boundary="${b}"; type="text/html"\r\n\r\n--${b}\r\nContent-Type: text/html; charset="utf-8"\r\nContent-Transfer-Encoding: 8bit\r\nContent-Location: file:///C:/document.htm\r\n\r\n${html}\r\n\r\n--${b}\r\nContent-Type: image/png\r\nContent-Transfer-Encoding: base64\r\nContent-Location: file:///C:/schema.png\r\n\r\n${png.replace(/.{76}/g, "$&\r\n")}\r\n\r\n--${b}--\r\n`;
      download(new Blob([mhtml], { type: "application/msword" }), `reseau-htb-${stamp(t)}.doc`);
    },
  };
})(window.HTB);
