// Exports : le schéma en SVG (fichier autonome) et le document Word de la journée.
// En mode API, le document Word sera produit par src/exports/word.py (python-docx) via une route d'export ;
// en mode démo, il est composé dans le navigateur au format MHTML, que Word ouvre directement.
window.HTB = window.HTB || {};
(function (HTB) {
  const esc = HTB.esc;

  function download(content, name, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(content instanceof Blob ? content : new Blob([content], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  const fileStamp = (t) => t.slice(0, 13).replace("T", "-") + "h";

  HTB.exportSvg = function (map, t) {
    download(map.exportSvg(`Réseau HTB Corse — ${HTB.time.label(t)}`), `reseau-htb-${fileStamp(t)}.svg`, "image/svg+xml");
  };

  async function svgToPngBase64(svgText) {
    const img = new Image();
    const url = URL.createObjectURL(new Blob([svgText], { type: "image/svg+xml" }));
    await new Promise((ok, ko) => { img.onload = ok; img.onerror = ko; img.src = url; });
    const c = document.createElement("canvas");
    c.width = img.naturalWidth || 1280;
    c.height = img.naturalHeight || 1600;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(img, 0, 0, c.width, c.height);
    URL.revokeObjectURL(url);
    return { data: c.toDataURL("image/png").split(",")[1], w: c.width, h: c.height };
  }

  /** Document Word (MHTML) : schéma, lignes ouvertes et leurs contraintes, risques N-1. */
  HTB.exportWord = async function ({ map, t, state, config, n1, constraintsByLine }) {
    const png = await svgToPngBase64(map.exportSvg("Réseau HTB Corse"));
    const ls = config.line_states;
    const open = state.lines.filter((l) => l.state !== "energized");
    const width = 560, height = Math.round((width * png.h) / png.w);
    const rows = open.map((l) => `<tr><td>${esc(l.id)}</td><td>${esc(ls[l.state]?.label || l.state)}</td><td>${esc(l.record_id || "")}</td><td>${(constraintsByLine[l.id] || []).map((c) => esc(c.text)).join("<br>")}</td></tr>`).join("");
    const risks = (n1?.risks || []).slice(0, 12).map((r) => `<tr><td>${esc(r.line_id)}</td><td>${esc(r.isolated_stations.join(", "))}</td></tr>`).join("");
    const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8">
<style>body{font-family:Arial;font-size:10.5pt;color:#14213D} h1{font-size:18pt;color:#0072B2} h2{font-size:13pt;color:#0072B2;margin-top:16pt}
table{border-collapse:collapse;width:100%} th{background:#0072B2;color:#fff;text-align:left} td,th{border:1px solid #C9D2E3;padding:4pt;font-size:9.5pt;vertical-align:top}</style></head>
<body><h1>Réseau HTB Corse — situation du ${esc(HTB.time.label(t))}</h1>
<p>État ${state.source === "historical" ? "historique" : "prévisionnel"} · ${open.length} ligne(s) hors état normal · ${(n1?.isolated_stations || []).length} poste(s) isolé(s).</p>
<h2>Schéma du réseau</h2><p><img src="schema.png" width="${width}" height="${height}"></p>
<h2>Lignes ouvertes et contraintes</h2>${open.length ? `<table><tr><th>Ligne</th><th>État</th><th>Référence</th><th>Contraintes</th></tr>${rows}</table>` : "<p>Toutes les lignes sont sous tension.</p>"}
<h2>Risques N-1</h2>${risks ? `<table><tr><th>Si cette ligne tombe</th><th>Postes isolés</th></tr>${risks}</table>` : "<p>Aucune ligne dont la perte isolerait un poste.</p>"}
<p style="color:#7A86A6;font-size:8.5pt">Données de démonstration anonymisées.</p></body></html>`;
    const b = "----=_HTB_" + Date.now();
    const mhtml = `MIME-Version: 1.0\r\nContent-Type: multipart/related; boundary="${b}"; type="text/html"\r\n\r\n--${b}\r\nContent-Type: text/html; charset="utf-8"\r\nContent-Transfer-Encoding: 8bit\r\nContent-Location: file:///C:/document.htm\r\n\r\n${html}\r\n\r\n--${b}\r\nContent-Type: image/png\r\nContent-Transfer-Encoding: base64\r\nContent-Location: file:///C:/schema.png\r\n\r\n${png.data.replace(/.{76}/g, "$&\r\n")}\r\n\r\n--${b}--\r\n`;
    download(new Blob([mhtml], { type: "application/msword" }), `reseau-htb-${fileStamp(t)}.doc`);
  };
})(window.HTB);
