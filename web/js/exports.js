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

  HTB.exports = {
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
