"""Interface web (web/) : fichiers présents, aucun appel réseau, données de démo fidèles au jeu anonymisé."""

import csv
import json
import re

import yaml

from src.config import ROOT, load_config

WEB = ROOT / "web"


def demo_payload(name):
    """Lit un objet JSON affecté à window.HTB.<name> dans web/js/demo-data.js."""
    text = (WEB / "js" / "demo-data.js").read_text(encoding="utf-8")
    match = re.search(rf"window\.HTB\.{name} = (\{{.*?\}});\n", text, re.S)
    assert match, f"{name} absent de demo-data.js"
    return json.loads(match.group(1))


def test_index_charge_des_scripts_qui_existent():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r'<script src="([^"]+)"', html)
    assert scripts, "aucun script chargé"
    for path in scripts + re.findall(r'<link rel="stylesheet" href="([^"]+)"', html):
        assert (WEB / path).exists(), path


def test_aucune_ressource_chargee_depuis_internet():
    for path in list(WEB.rglob("*.html")) + list(WEB.rglob("*.js")) + list(WEB.rglob("*.css")):
        if "vendor" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'(src|href)=["\']https?://', text), path
        assert "@import url(http" not in text, path


def test_donnees_de_demo_conformes_au_jeu_anonymise():
    demo = demo_payload("DEMO")
    with open(ROOT / "data" / "demo" / "postes.csv", encoding="utf-8") as f:
        stations = [row["name"] for row in csv.DictReader(f)]
    with open(ROOT / "data" / "demo" / "lignes.csv", encoding="utf-8") as f:
        lines = [row["name"] for row in csv.DictReader(f)]
    assert sorted(s["id"] for s in demo["network"]["stations"]) == sorted(stations)
    assert sorted(l["id"] for l in demo["network"]["lines"]) == sorted(lines)
    known = set(stations)
    for line in demo["network"]["lines"]:
        assert line["from"] in known and line["to"] in known, line["id"]
    for record in demo["history"] + demo["works"]:
        assert record["line_id"] in set(lines), record["id"]


def test_copie_de_la_configuration_d_affichage_a_jour():
    config = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
    assert demo_payload("DEMO_CONFIG") == config["display"], "relancer la génération de web/js/demo-data.js"



def test_les_reponses_perimees_sont_ignorees():
    """Une réponse de l'API arrivée après une demande plus récente ne doit pas être affichée.

    Sans cette garde, changer vite de date (ou de simulation) pouvait afficher l'état
    d'une autre date que celle choisie, et les contraintes d'une ligne sous une autre.
    """
    for page in ("reseau", "comparer"):
        code = (WEB / "js" / "pages" / f"{page}.js").read_text(encoding="utf-8")
        body = re.search(r"async function refresh\(\) \{(.*?)\n    \}", code, re.S)
        assert body, f"refresh introuvable dans {page}.js"
        assert "const seq = ++refreshSeq" in body.group(1), f"{page}.js ne numérote pas ses demandes"
        assert re.search(r"if \(seq !== refreshSeq[^)]*\) return", body.group(1)), f"{page}.js n'ignore pas les réponses périmées"
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert reseau.index('const box = el.querySelector("#ctr")') < reseau.index("await api.constraints(sel.id)"), \
        "la zone des contraintes doit être prise avant l'attente"
    assert "box?.isConnected" in reseau


def test_carte_hors_ligne_par_defaut():
    """Le fond de carte par défaut ne charge rien d'internet ; les fonds en ligne sont des options."""
    text = (WEB / "js" / "map.js").read_text(encoding="utf-8")
    fonds = re.search(r"const BASEMAPS = \{(.*?)\n  \};", text, re.S).group(1)
    hors_ligne = re.search(r'"hors-ligne": \{([^}]*)\}', fonds).group(1)
    assert "url" not in hors_ligne, "le fond hors ligne ne doit avoir aucune adresse"
    assert 'this.basemap = "hors-ligne";' in text, "le fond affiché au chargement doit être le fond hors ligne"
    assert 'this.setBasemap("hors-ligne");' in text


def test_bibliotheque_de_carte_copiee_dans_vendor():
    for name in ("leaflet.js", "leaflet.css", "LICENSE.txt"):
        assert (WEB / "vendor" / "leaflet" / name).exists(), name


def test_communes_et_epci_embarques():
    text = (WEB / "js" / "corse-communes.js").read_text(encoding="utf-8")
    data = json.loads(text[text.index("window.HTB.COMMUNES = ") + len("window.HTB.COMMUNES = "):].rstrip().rstrip(";"))
    assert len(data["communes"]["features"]) == 360
    assert len(data["epcis"]["features"]) == 19
    assert all(f["properties"]["nom"] and f["properties"]["epci"] for f in data["communes"]["features"])


def test_noms_des_postes_a_jour():
    """web/js/noms-postes.js est la copie de config/noms_postes.csv."""
    text = (WEB / "js" / "noms-postes.js").read_text(encoding="utf-8")
    data = json.loads(text[text.index("window.HTB.NOMS_POSTES = ") + len("window.HTB.NOMS_POSTES = "):].rstrip().rstrip(";"))
    with (ROOT / "config" / "noms_postes.csv").open(encoding="utf-8", newline="") as fh:
        attendu = {row["poste"]: row["nom"] for row in csv.DictReader(fh)}
    assert data == attendu, "regénérer web/js/noms-postes.js depuis config/noms_postes.csv"


def test_routes_du_plan_hors_ligne_embarquees():
    text = (WEB / "js" / "corse-routes.js").read_text(encoding="utf-8")
    assert "OpenStreetMap" in text
    data = json.loads(text[text.index("window.HTB.ROUTES = ") + len("window.HTB.ROUTES = "):].rstrip().rstrip(";"))
    assert data["axes"] and data["secondaires"]


def test_legende_repliee_par_defaut_et_choix_retenu():
    """La légende ne couvre pas la carte au chargement : elle s'ouvre au clic et le choix est retenu."""
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert "legende(true)" not in reseau
    assert 'localStorage.getItem("htb-legende") === "ouverte"' in reseau
    assert 'aria-controls="legende-contenu"' in reseau


def test_capacite_dynamique_calculee_avec_un_vent_prudent():
    """La capacité ne dépend plus du vent maximal du jour (trop optimiste) : seuils et vent dans display.meteo."""
    import math
    engine = (WEB / "js" / "demo-engine.js").read_text(encoding="utf-8")
    assert "capacityFactor(temp)" in engine and "capacityFactor(temp, wind)" not in engine
    c = load_config()["display"]["meteo"]
    h = lambda v: 1 + 1.5 * math.sqrt(v)
    factor = lambda t: math.sqrt((c["conductor_max_c"] - t) * h(c["design_wind_ms"]) / ((c["conductor_max_c"] - c["reference_air_c"]) * h(c["reference_wind_ms"])))
    assert 1.15 < factor(8) < 1.3      # janvier : environ +22 %
    assert 1.0 < factor(24) < 1.1      # août : environ +6 %
    assert c["factor_min"] < 1 < c["factor_max"]


def test_fin_des_travaux_prevus_incluse_comme_dans_la_base():
    # La dernière heure d'un chantier 2027 est indisponible dans la base : le moteur démo doit la compter.
    engine = (WEB / "js" / "demo-engine.js").read_text(encoding="utf-8")
    assert "ms <= toMs(record.end)" in engine
    assert 'active(r, ms, t >= "2026")' in engine


def test_carte_affiche_le_nom_officiel_avant_la_commune():
    source = (WEB / "js" / "map.js").read_text(encoding="utf-8")
    assert "if (st.official) { st.name = st.official; continue; }" in source


def test_programme_affiche_les_noms_des_postes():
    source = (WEB / "js" / "pages" / "programme.js").read_text(encoding="utf-8")
    assert "const nom = " in source and "const ligne = " in source


def test_pied_de_page_ne_dit_plus_anonymise():
    for path in (WEB / "index.html", WEB / "js" / "exports.js"):
        assert "anonymis" not in path.read_text(encoding="utf-8")


def test_projet_refuse_par_l_api_signale_sans_bloquer_l_interface():
    """Un projet refusé (422) ne fige plus la carte : l'analyse est refaite sans lui et la raison est affichée."""
    api = (WEB / "js" / "api.js").read_text(encoding="utf-8")
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert "typeof b.detail" in api and "err.status = r.status" in api
    assert "err.status !== 422" in reseau and "api.n1(t, S.virtual.filter((id) => !estProjet(id)), null)" in reseau
    assert "rs-projet-refuse" in reseau


def test_outil_de_placement_prioritaire_sur_les_objets_de_la_carte():
    """Avec « + Poste » ou « Déplacer », un clic sur une ligne, un poste ou une commune place l'élément."""
    carte = (WEB / "js" / "map.js").read_text(encoding="utf-8")
    assert carte.count("this.placer(e)") == 5


def test_poste_du_projet_pose_seulement_sur_la_terre():
    """Un clic en mer ne pose aucun poste : contour de la Corse vérifié avant placement, curseur « interdit »."""
    projet = (WEB / "js" / "projet.js").read_text(encoding="utf-8")
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert "function onLand(lat, lon)" in projet and "HTB.CONTOUR" in projet
    assert "if (!HTB.projet.onLand(ll.lat, ll.lng))" in reseau
    assert "rs-hors-terre" in reseau
    contour = (WEB / "js" / "corse-contour.js").read_text(encoding="utf-8")
    assert '"type":"FeatureCollection"' in contour


def test_risques_n1_affichent_la_capacite_de_reprise():
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    moteur = (WEB / "js" / "demo-engine.js").read_text(encoding="utf-8")
    assert "S.n1.backup" in reseau and "déficit de reprise" in reseau
    assert "result.backup = backup(t, result)" in moteur


def test_conflits_du_programme_juges_par_paire_sur_le_reseau_complet():
    """Chaque paire est évaluée seule : le second « sans » ne doit pas repartir d'un programme déjà amputé."""
    moteur = (WEB / "js" / "demo-engine.js").read_text(encoding="utf-8")
    assert "const both = isolatedWith([a, b]), onlyA = isolatedWith([a]), onlyB = isolatedWith([b]);" in moteur
    assert "keep(" not in moteur


def test_reprise_non_renseignee_affichee():
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert "capacité de reprise non renseignée" in reseau


def test_curseur_de_l_annee_avec_reperes_des_coupures():
    ui = (WEB / "js" / "ui.js").read_text(encoding="utf-8")
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    api = (WEB / "js" / "api.js").read_text(encoding="utf-8")
    assert "HTB.timeSlider = function" in ui and 'type="range"' in ui and "rs-repere" in ui
    assert "HTB.timeSlider($(\"#curseur\")" in reseau and "curseur.set(t);" in reseau
    assert "/events?period=" in api and "E.events(period)" in api


def test_curseur_zoome_a_la_molette():
    ui = (WEB / "js" / "ui.js").read_text(encoding="utf-8")
    assert 'addEventListener("wheel"' in ui and "passive: false" in ui
    assert '["Année", Infinity], ["Mois", 31 * DAY], ["Semaine", 7 * DAY], ["Jour", DAY]' in ui


def test_onglet_tableau_de_bord():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    assert 'href="#/tableau"' in index and "js/pages/tableau.js" in index
    assert "dashboard" in (WEB / "js" / "api.js").read_text(encoding="utf-8")
    assert "function dashboard" in (WEB / "js" / "demo-engine.js").read_text(encoding="utf-8")


def test_comparer_a_et_b_sur_le_meme_curseur():
    comparer = (WEB / "js" / "pages" / "comparer.js").read_text(encoding="utf-8")
    ui = (WEB / "js" / "ui.js").read_text(encoding="utf-8")
    assert 'keys: ["a", "b"]' in comparer and "data-cible" not in comparer   # plus de sélection A / B
    assert 'curseur.set(C.a, "a"); curseur.set(C.b, "b");' in comparer
    assert "rs-poignee" in ui and "nearest(" in ui


def test_tableau_de_bord_periode_au_curseur_et_export():
    tableau = (WEB / "js" / "pages" / "tableau.js").read_text(encoding="utf-8")
    ui = (WEB / "js" / "ui.js").read_text(encoding="utf-8")
    assert "HTB.periodSlider(" in tableau and "api.dashboard(period, debut, fin)" in tableau
    assert "HTB.periodSlider = function" in ui and 'data-b="lo"' in ui and 'data-b="hi"' in ui and "setRange(" in ui
    assert "dashboardXlsxUrl" in (WEB / "js" / "api.js").read_text(encoding="utf-8")
    assert "dashboardCsv(" in (WEB / "js" / "exports.js").read_text(encoding="utf-8")


def test_menu_projet_positionne_et_refermable():
    css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    # Le bandeau Édition sert de repère au menu, sans reprendre ses anciens décalages (left: 50 %).
    assert ".rs-surcouche > .rs-simulation { grid-column: 2; grid-row: 2; align-self: start; justify-self: start; position: relative; left: auto; top: auto;" in css
    assert "function menuProjet(ouvert)" in reseau and 'e.key !== "Escape"' in reseau
    assert 'document.removeEventListener("mousedown", fermerMenuProjet)' in reseau


def test_onglet_statistiques_entre_comparer_et_programme():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    assert ">Statistiques</a>" in index and "Tableau de bord</a>" not in index
    assert index.index('data-page="comparer"') < index.index('data-page="tableau"') < index.index('data-page="programme"')


def test_page_methode_a_jour():
    methode = (WEB / "js" / "pages" / "methode.js").read_text(encoding="utf-8")
    assert "jeu anonymisé" not in methode                       # noms officiels autorisés par EDF
    assert "m.gust_alert_kmh" in methode and "m.heat_alert_mean_c" in methode   # seuils lus dans la configuration
    for mot in ("Capacité de reprise", "Statistiques", "projet", "Exports", "pédagogique"):
        assert mot in methode


def test_exports_professionnels():
    """Les exports partagent une planche cartographique et un rapport ; les statistiques sortent en Excel."""
    exports = (WEB / "js" / "exports.js").read_text(encoding="utf-8")
    planche = (WEB / "js" / "planche.js").read_text(encoding="utf-8")
    for name in ("dashboardXlsx(", "svg(doc)", "png(doc)", "pdf(doc)", "word(doc)", "function reportBody("):
        assert name in exports, name
    # Le rapport a ses rubriques, et la planche ses éléments de carte.
    for text in ("Carte de situation", "Lignes hors tension et contraintes associées", "Risques N-1"):
        assert text in exports, text
    for text in ("LÉGENDE", " km", "numbers.set("):
        assert text in planche, text
    # Aucune ressource externe dans les documents produits.
    assert not re.search(r"https?://(?!www\.w3\.org|schemas\.)", planche), "la planche ne doit rien charger d'internet"


def test_bouton_editer_orange_quand_actif():
    css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
    assert ".rs-interrupteur#simulation.on { background: var(--orange);" in css


def test_ligne_physique_du_projet_consignable():
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    carte = (WEB / "js" / "map.js").read_text(encoding="utf-8")
    assert "if (!depuisListe && lp?.physical && S.simulation) basculer(HTB.projet.lineId(lp));" in reseau
    assert 'id="p-ouvrir"' in reseau and "projetAnalyse()" in reseau
    assert "api.n1(t, virtuelsReseau(), p)" in reseau            # l'API ne reçoit jamais d'identifiant « +A-B »
    assert "coupee ? ls.virtual_outage" in carte


def test_unite_des_transits_sur_la_carte():
    for f in ("map.js", "schema.js"):
        assert "units?.power" in (WEB / "js" / f).read_text(encoding="utf-8")


def test_bandeau_edition_orange():
    css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
    assert '.rs-simulation, :root:not([data-theme="sombre"]) .rs-simulation { background: #FFF3EC; border-color: var(--orange); }' in css


def test_touche_suppr_supprime_l_element_du_projet():
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert "function supprimerDuProjet(sel)" in reseau and 'e.key !== "Delete"' in reseau
    assert 'e.target.closest?.("input, select, textarea, [contenteditable]")' in reseau   # pas pendant une saisie
    assert 'document.removeEventListener("keydown", onSupprKey)' in reseau


def test_sans_bouton_meteo_mais_panneau_accessible():
    reseau = (WEB / "js" / "pages" / "reseau.js").read_text(encoding="utf-8")
    assert 'id="ouvrir-meteo"' not in reseau
    assert 'id="couches-meteo"' in reseau and 'e.target.closest("#couches-meteo")' in reseau
