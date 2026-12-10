"""Interface web (web/) : fichiers présents, aucun appel réseau, données de démo fidèles au jeu anonymisé."""

import csv
import json
import re

import yaml

from src.config import ROOT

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
