// Schéma du réseau en SVG : postes placés par leurs coordonnées (ou x, y de l'API), lignes colorées
// selon l'état (couleurs et traits lus dans la configuration), couches, comparaison, alertes N-1.
// Zoom par boutons, molette et glisser ; traits et noms gardent une taille constante à l'écran.
window.HTB = window.HTB || {};
(function (HTB) {
  const NS = "http://www.w3.org/2000/svg";
  const W = 640, PAD = 34, PAD_RIGHT = 120;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function projection(stations) {
    if (stations.every((s) => s.latitude != null)) {
      const lons = stations.map((s) => s.longitude), lats = stations.map((s) => s.latitude);
      const [lo0, lo1, la0, la1] = [Math.min(...lons), Math.max(...lons), Math.min(...lats), Math.max(...lats)];
      const k = Math.cos(((la0 + la1) / 2) * Math.PI / 180);
      const scale = (W - PAD - PAD_RIGHT) / ((lo1 - lo0) * k);
      const H = (la1 - la0) * scale + 2 * PAD;
      return { H, pos: (s) => ({ x: PAD + (s.longitude - lo0) * k * scale, y: PAD + (la1 - s.latitude) * scale }) };
    }
    const xs = stations.map((s) => s.x), ys = stations.map((s) => s.y);
    const scale = (W - PAD - PAD_RIGHT) / Math.max(1, Math.max(...xs) - Math.min(...xs));
    const H = (Math.max(...ys) - Math.min(...ys)) * scale + 2 * PAD;
    return { H, pos: (s) => ({ x: PAD + (s.x - Math.min(...xs)) * scale, y: PAD + (s.y - Math.min(...ys)) * scale }) };
  }

  class NetworkMap {
    constructor(container, { config, network, onSelect }) {
      this.el = container;
      this.config = config;
      this.network = network;
      this.onSelect = onSelect;
      const proj = projection(network.stations);
      this.H = proj.H;
      this.pos = new Map(network.stations.map((s) => [s.id, proj.pos(s)]));
      this.full = { x: 0, y: 0, w: W, h: this.H };
      this.view = { ...this.full };
      this.opts = {};
      this.circuitRank = this.ranks();
      container.innerHTML = `<svg class="map-svg" xmlns="${NS}" role="img" aria-label="Schéma du réseau HTB"></svg>
        <div class="map-zoom" role="group" aria-label="Zoom">
          <button data-z="in" title="Zoomer (+)">+</button><span></span><button data-z="out" title="Dézoomer (−)">−</button>
          <button data-z="fit" title="Tout le réseau (0)">⤢</button></div>`;
      this.svg = container.querySelector("svg");
      this.bindZoom();
      new ResizeObserver(() => this.draw()).observe(container);
    }

    ranks() {
      const groups = new Map();
      for (const l of this.network.lines) {
        const key = [l.from, l.to].sort().join("|");
        groups.set(key, [...(groups.get(key) || []), l.id]);
      }
      const out = new Map();
      for (const ids of groups.values()) ids.forEach((id, i) => out.set(id, i - (ids.length - 1) / 2));
      return out;
    }

    update(opts) {
      this.opts = { ...this.opts, ...opts };
      this.draw();
    }

    zoom(f, cx = 0.5, cy = 0.5) {
      const v = this.view;
      const w = Math.min(W, Math.max(W / 6, v.w / f)), h = (w * this.H) / W;
      this.view = { x: v.x + (v.w - w) * cx, y: v.y + (v.h - h) * cy, w, h };
      this.draw();
    }

    bindZoom() {
      this.el.querySelector(".map-zoom").addEventListener("click", (e) => {
        const z = e.target.dataset.z;
        if (z === "in") this.zoom(1.4);
        if (z === "out") this.zoom(1 / 1.4);
        if (z === "fit") { this.view = { ...this.full }; this.draw(); }
      });
      this.svg.addEventListener("wheel", (e) => {
        e.preventDefault();
        const r = this.svg.getBoundingClientRect();
        this.zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
      }, { passive: false });
      let drag = null;
      this.svg.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, v: { ...this.view }, moved: false }; });
      window.addEventListener("pointermove", (e) => {
        if (!drag) return;
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (!drag.moved && Math.hypot(dx, dy) < 4) return;
        drag.moved = true;
        const k = this.scale();
        this.view = { ...drag.v, x: drag.v.x - dx / k, y: drag.v.y - dy / k };
        this.draw();
      });
      window.addEventListener("pointerup", () => setTimeout(() => (drag = null), 0));
      this.svg.addEventListener("click", (e) => {
        if (drag?.moved) return;
        const g = e.target.closest("[data-line],[data-station]");
        if (!g) return this.onSelect?.(null);
        const r = this.el.getBoundingClientRect();
        this.onSelect?.(g.dataset.line ? { type: "line", id: g.dataset.line } : { type: "station", id: g.dataset.station }, { x: e.clientX - r.left, y: e.clientY - r.top });
      });
      window.addEventListener("keydown", (e) => {
        if (e.target.closest("input,select,textarea") || !this.el.offsetParent) return;
        if (e.key === "+" || e.key === "=") this.zoom(1.4);
        if (e.key === "-") this.zoom(1 / 1.4);
        if (e.key === "0") { this.view = { ...this.full }; this.draw(); }
      });
    }

    /** Centre la vue sur une ligne, zoomée. */
    focusLine(id, factor = 2.6) {
      const l = this.network.lines.find((x) => x.id === id);
      const a = this.pos.get(l.from), b = this.pos.get(l.to);
      const w = W / factor, h = (w * this.H) / W;
      this.view = { x: (a.x + b.x) / 2 - w / 2, y: (a.y + b.y) / 2 - h / 2, w, h };
      this.draw();
    }

    /** Pixels d'écran par unité du schéma. */
    scale() {
      const r = this.el.getBoundingClientRect();
      return Math.min(r.width / this.view.w, r.height / this.view.h) || 1;
    }

    draw() {
      const { state, layers = new Set(), diff, n1, virtual = [], selection, transits, focus } = this.opts;
      const cfg = this.config, ls = cfg.line_states, u = 1 / this.scale();
      const byLine = new Map((state?.lines || []).map((l) => [l.id || l.line_id, l]));
      const changed = new Map((diff?.changes || []).map((c) => [c.line_id, c]));
      const critical = new Map((n1?.risks || []).map((r) => [r.line_id, r]));
      const isolated = new Set(n1?.isolated_stations || []);
      const virt = new Set(virtual);
      const show = (id) => layers.has(id);
      const lw = cfg.line_width || 3;
      const cx = W / 2;
      let s = `<rect x="${-W}" y="${-this.H}" width="${W * 3}" height="${this.H * 3}" class="map-bg"/>`;

      if (show("lines")) for (const l of this.network.lines) {
        const a = this.pos.get(l.from), b = this.pos.get(l.to);
        if (!a || !b) continue;
        const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1;
        const o = (this.circuitRank.get(l.id) || 0) * 6 * u, nx = (-dy / len) * o, ny = (dx / len) * o;
        const [x1, y1, x2, y2] = [a.x + nx, a.y + ny, b.x + nx, b.y + ny];
        const st = byLine.get(l.id);
        const key = virt.has(l.id) ? "virtual_outage" : (st?.state || "unknown");
        const style = ls[key] || ls.unknown;
        const ch = changed.get(l.id);
        let color = style.color, width = lw * 1.25 * u, opacity = 1;
        // Comparaison : une ligne qui change prend la couleur de son état en B, sur un halo « modifié ».
        const halo = diff && ch ? (cfg.diff[ch.change] || cfg.diff.changed).color : null;
        if (diff) { if (ch) width *= 1.7; else { color = "#B9C3D6"; opacity = 0.75; } }
        const dash = (!diff || ch) && style.dash ? style.dash.split(" ").map((v) => v * 1.4 * u).join(" ") : "";
        const sel = selection?.type === "line" && selection.id === l.id;
        s += `<g class="line" data-line="${esc(l.id)}" opacity="${opacity}">`;
        if (show("n1_alerts") && critical.has(l.id) && !diff) s += `<line class="alert" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${cfg.n1.critical_line.color}" stroke-opacity=".35" stroke-width="${width + 9 * u}" stroke-linecap="round"/>`;
        if (halo) s += `<line class="${focus === l.id ? "focus" : ""}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${focus === l.id ? "#14213D" : halo}" stroke-opacity="${focus === l.id ? 0.35 : 0.6}" stroke-width="${width + (focus === l.id ? 18 : 13) * u}" stroke-linecap="round"/>`;
        if (sel) s += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#14213D" stroke-opacity=".28" stroke-width="${width + 8 * u}" stroke-linecap="round"/>`;
        s += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}" ${dash ? `stroke-dasharray="${dash}"` : 'stroke-linecap="round"'}/>`;
        if (show("transits") && transits && key === "energized") {
          const v = transits(l.id);
          if (v != null && len / u > 60) s += `<text class="transit" x="${(x1 + x2) / 2 + (dy / len) * 10 * u}" y="${(y1 + y2) / 2 - (dx / len) * 10 * u}" font-size="${10.5 * u}" stroke-width="${3 * u}" text-anchor="middle">${Math.round(v)}</text>`;
        }
        s += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="transparent" stroke-width="${16 * u}"><title>${esc(l.name || l.id)} — ${esc(style.label)}</title></line></g>`;
      }

      const sc = cfg.stations;
      for (const st of this.network.stations) {
        const p = this.pos.get(st.id);
        const r = (sc.radius + 1.5) * u;
        const sel = selection?.type === "station" && selection.id === st.id;
        const right = p.x > cx;
        s += `<g class="station" data-station="${esc(st.id)}" transform="translate(${p.x},${p.y})">`;
        if (show("n1_alerts") && isolated.has(st.id) && !diff) s += `<circle class="pulse" r="${r + 7 * u}" fill="none" stroke="${cfg.n1.isolated_station.color}" stroke-width="${3 * u}"/>`;
        if (sel) s += `<circle r="${r + 5 * u}" fill="none" stroke="#14213D" stroke-width="${2.5 * u}"/>`;
        if (show("stations")) s += `<circle r="${r}" fill="${sc.color}" stroke="#fff" stroke-width="${2 * u}"/>`;
        if (show("station_names")) s += `<text class="name" x="${right ? r + 5 * u : -r - 5 * u}" y="${4 * u}" text-anchor="${right ? "start" : "end"}" font-size="${(sc.label_size + 1.5) * u}" stroke-width="${3.5 * u}">${esc(st.name)}</text>`;
        s += `<circle r="${r + 7 * u}" fill="transparent"><title>${esc(st.name)}</title></circle></g>`;
      }
      this.svg.setAttribute("viewBox", `${this.view.x} ${this.view.y} ${this.view.w} ${this.view.h}`);
      this.svg.dataset.full = `0 0 ${W} ${this.H}`;
      this.svg.innerHTML = s;
      this.el.querySelector(".map-zoom span").textContent = `${Math.round((W / this.view.w) * 100)} %`;
    }

    /** Cadre du schéma entier, agrandi pour contenir tout ce qui est dessiné (noms des postes compris). */
    exportBox(margin = 8) {
      let x0 = 0, y0 = 0, x1 = W, y1 = this.H;
      const ctm = this.svg.getScreenCTM();
      if (!ctm) return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }; // schéma non affiché
      const toSvg = ctm.inverse();
      for (const el of this.svg.children) {
        if (el.classList.contains("map-bg")) continue;
        // Position à l'écran (transformations comprises), reconvertie en coordonnées du schéma.
        const r = el.getBoundingClientRect();
        if (!r.width && !r.height) continue;
        const a = new DOMPoint(r.left, r.top).matrixTransform(toSvg);
        const b = new DOMPoint(r.right, r.bottom).matrixTransform(toSvg);
        x0 = Math.min(x0, a.x - margin); y0 = Math.min(y0, a.y - margin);
        x1 = Math.max(x1, b.x + margin); y1 = Math.max(y1, b.y + margin);
      }
      return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    }

    /** Le schéma entier en SVG autonome (styles en ligne), pour l'export. */
    exportSvg(title) {
      const clone = this.svg.cloneNode(true);
      const box = this.exportBox();
      clone.setAttribute("viewBox", `${box.x} ${box.y} ${box.w} ${box.h}`);
      clone.setAttribute("width", Math.round(box.w * 2));
      clone.setAttribute("height", Math.round(box.h * 2));
      clone.querySelector(".map-bg")?.setAttribute("fill", "#EEF3FA");
      clone.querySelectorAll("text.name").forEach((t) => { t.setAttribute("fill", "#14213D"); t.setAttribute("stroke", "#fff"); t.setAttribute("paint-order", "stroke"); t.setAttribute("font-weight", "700"); t.setAttribute("font-family", "Arial, sans-serif"); });
      clone.querySelectorAll("text.transit").forEach((t) => { t.setAttribute("fill", "#3B4A6B"); t.setAttribute("stroke", "#fff"); t.setAttribute("paint-order", "stroke"); t.setAttribute("font-family", "Arial, sans-serif"); });
      clone.querySelectorAll("text:not(.name):not(.transit)").forEach((t) => t.setAttribute("font-family", "Arial, sans-serif"));
      clone.querySelectorAll("title").forEach((t) => t.remove());
      clone.insertAdjacentHTML("afterbegin", `<title>${esc(title)}</title>`);
      return `<?xml version="1.0" encoding="UTF-8"?>\n` + new XMLSerializer().serializeToString(clone);
    }
  }

  HTB.NetworkMap = NetworkMap;
  HTB.esc = esc;
})(window.HTB);
