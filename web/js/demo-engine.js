// Moteur du mode démo : répond au contrat de l'API (/network, /state, /diff, /constraints, N-1)
// à partir des données fictives de demo-data.js, sans serveur ni base de données.
// En mode API, ces réponses viennent de FastAPI (src/api), qui s'appuie sur src/core.
window.HTB = window.HTB || {};
(function (HTB) {
  const D = HTB.DEMO;
  const { toMs } = HTB.time;
  const PRIORITY = { out_of_service: 3, degraded: 2, energized: 1 };

  function recordsFor(t) {
    return t < "2026" ? D.history : D.works;
  }

  function active(record, ms) {
    return toMs(record.start) <= ms && (record.end === null || ms < toMs(record.end));
  }

  function lineState(lineId, t) {
    const ms = toMs(t);
    const hits = recordsFor(t).filter((r) => r.line_id === lineId && active(r, ms));
    if (!hits.length) return { state: "energized", source: t < "2026" ? "historical" : "forecast", record_id: null };
    hits.sort((a, b) => PRIORITY[b.state] - PRIORITY[a.state]);
    return { state: hits[0].state, source: t < "2026" ? "historical" : "forecast", record_id: hits[0].id, start: hits[0].start, end: hits[0].end, note: hits[0].note || null };
  }

  function state(t) {
    return {
      timestamp: t,
      source: t < "2026" ? "historical" : "forecast",
      stations: D.network.stations,
      lines: D.network.lines.map((l) => ({ ...l, ...lineState(l.id, t) })),
    };
  }

  function diff(t1, t2) {
    const a = new Map(state(t1).lines.map((l) => [l.id, l]));
    const changes = state(t2).lines
      .filter((l) => a.get(l.id).state !== l.state)
      .map((l) => ({ line_id: l.id, change: "changed", before: a.get(l.id), after: l }));
    return { t1, t2, changes };
  }

  function constraints(lineId) {
    return { line_id: lineId, constraints: D.constraints.filter((c) => c.line_id === lineId) };
  }

  // Analyse topologique N-1, même principe que src/core/n1.py : composante principale, postes isolés,
  // et pour chaque ligne restante, les postes qui seraient isolés si elle tombait.
  function components(stationIds, lines) {
    const adj = new Map(stationIds.map((s) => [s, []]));
    lines.forEach((l) => { adj.get(l.from)?.push(l.to); adj.get(l.to)?.push(l.from); });
    const seen = new Set(), out = [];
    for (const s of stationIds) {
      if (seen.has(s)) continue;
      const comp = [s], stack = [s];
      seen.add(s);
      while (stack.length) for (const n of adj.get(stack.pop())) if (!seen.has(n)) { seen.add(n); comp.push(n); stack.push(n); }
      out.push(comp);
    }
    return out;
  }
  const largest = (ids, lines) => new Set(components(ids, lines).sort((a, b) => b.length - a.length)[0] || []);

  function n1(t, virtualOutages) {
    const st = state(t);
    const ids = st.stations.map((s) => s.id);
    const virtual = new Set(virtualOutages);
    const available = st.lines.filter((l) => l.state !== "out_of_service" && !virtual.has(l.id));
    const main = largest(ids, available);
    const risks = [];
    for (const l of available) {
      const rest = largest(ids, available.filter((x) => x.id !== l.id));
      const lost = [...main].filter((s) => !rest.has(s));
      if (lost.length) risks.push({ line_id: l.id, isolated_stations: lost.sort() });
    }
    return {
      isolated_stations: ids.filter((s) => !main.has(s)).sort(),
      already_open_lines: st.lines.filter((l) => l.state === "out_of_service" || virtual.has(l.id)).map((l) => l.id).sort(),
      risks: risks.sort((a, b) => b.isolated_stations.length - a.isolated_stations.length || a.line_id.localeCompare(b.line_id)),
    };
  }

  /** Transit moyen (MW) d'une ligne pour le mois et l'heure de t — données 2025. */
  function transit(lineId, t) {
    const d = new Date(toMs(t));
    const serie = D.transits_2025[lineId];
    return serie ? serie[d.getUTCMonth() * 24 + d.getUTCHours()] : null;
  }

  HTB.demoEngine = { state, diff, constraints, n1, transit, network: () => D.network, config: () => HTB.DEMO_CONFIG, antenna: (id) => D.antenna_stations[id] || null };
})(window.HTB);
