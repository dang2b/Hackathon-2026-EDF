// Accès aux données de l'interface. Deux modes :
//  - démo (par défaut) : données fictives de demo-data.js, aucun serveur nécessaire ;
//  - API : ajouter ?api=http://127.0.0.1:8000 à l'adresse de la page pour interroger FastAPI.
window.HTB = window.HTB || {};
(function (HTB) {
  const base = new URLSearchParams(location.search).get("api");
  const E = HTB.demoEngine;

  async function get(path) {
    const r = await fetch(base.replace(/\/$/, "") + path);
    if (!r.ok) throw new Error(`${path} : ${r.status}`);
    return r.json();
  }
  const q = encodeURIComponent;

  HTB.api = {
    mode: base ? "api" : "demo",
    config: () => (base ? get("/config") : Promise.resolve(E.config())),
    network: () => (base ? get("/network") : Promise.resolve(E.network())),
    state: (t) => (base ? get(`/state?t=${q(t)}`) : Promise.resolve(E.state(t))),
    diff: (t1, t2) => (base ? get(`/diff?t1=${q(t1)}&t2=${q(t2)}`) : Promise.resolve(E.diff(t1, t2))),
    constraints: (id) => (base ? get(`/constraints/${q(id)}`) : Promise.resolve(E.constraints(id))),
    n1: (t, virtual) => (base ? get(`/n1?t=${q(t)}&line_ids=${q(virtual.join(","))}`) : Promise.resolve(E.n1(t, virtual))),
    /** Adresse du document Word produit par l'API (python-docx), ou null en mode démo. */
    wordUrl: (t) => (base ? `${base.replace(/\/$/, "")}/export/word?t=${q(t)}` : null),
    transit: (id, t) => E.transit(id, t),
    antenna: (id) => E.antenna(id),
  };
})(window.HTB);
