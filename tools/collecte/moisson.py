"""Interroge les catalogues ouverts et tient l'inventaire des pistes, sans doublon.

Usage : python -I tools/collecte/moisson.py
Lit    : tools/collecte/requetes.json
Écrit  : docs/inventaire/pistes.jsonl (une notice par ligne)

Sources : API catalogue de la Wellcome Collection et recherche d'Internet Archive.
Une notice moissonnée n'est pas vérifiée : elle n'entre dans l'Index qu'après lecture du fac-similé.
"""
import datetime
import json
import pathlib
import re
import time
import unicodedata
import urllib.parse
import urllib.request

RACINE = pathlib.Path(__file__).resolve().parents[2]
REQUETES = json.loads((RACINE / "tools/collecte/requetes.json").read_text("utf-8"))
SORTIE = RACINE / "docs/inventaire/pistes.jsonl"
UA = {"User-Agent": "IndexCollector/1.0"}


def lire(url):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 ** n)
    print("ÉCHEC", url, err)
    return {}


def cle(titre, date):
    """Clé de rapprochement : deux numérisations d'une même édition tombent ensemble."""
    t = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", t)[:60] + "|" + (re.search(r"\d{4}", date or "") or [""])[0]


def wellcome(q):
    p = {"query": q, "pageSize": 40, "availabilities": "online", "include": "identifiers,languages,production,contributors"}
    for w in lire("https://api.wellcomecollection.org/catalogue/v2/works?" + urllib.parse.urlencode(p)).get("results", []):
        loc = next((l for i in w.get("items", []) for l in i.get("locations", [])), {})
        date = "; ".join(d["label"] for p_ in w.get("production", []) for d in p_.get("dates", []))
        b = next((i["value"] for i in w.get("identifiers", []) if i["identifierType"]["id"] == "sierra-system-number"), None)
        yield {
            "id": f"wellcome:{w['id']}", "titre": w["title"], "date": date, "cote": w.get("referenceNumber"),
            "auteurs": [c["agent"]["label"] for c in w.get("contributors", [])],
            "langues": [l["label"] for l in w.get("languages", [])], "type": w.get("workType", {}).get("label"),
            "institution": "Wellcome Collection", "url": f"https://wellcomecollection.org/works/{w['id']}", "sierra": b,
            "licence": (loc.get("license") or {}).get("label"),
        }


def archive(q):
    p = [("q", f"({q}) AND mediatype:texts"), ("rows", 25), ("output", "json"), ("sort[]", "downloads desc")]
    p += [("fl[]", f) for f in ("identifier", "title", "date", "creator", "language", "licenseurl", "collection", "imagecount")]
    for d in lire("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(p)).get("response", {}).get("docs", []):
        if "inlibrary" in d.get("collection", []) or "printdisabled" in d.get("collection", []):
            continue  # prêt contrôlé : ni téléchargement ni redistribution
        liste = lambda v: v if isinstance(v, list) else [v] if v else []
        yield {
            "id": f"ia:{d['identifier']}", "titre": " ".join(liste(d.get("title"))), "date": str(d.get("date", ""))[:10],
            "auteurs": liste(d.get("creator")), "langues": liste(d.get("language")), "vues": d.get("imagecount"),
            "institution": "Internet Archive", "url": f"https://archive.org/details/{d['identifier']}", "licence": d.get("licenseurl"),
        }


def main():
    pistes = {}
    if SORTIE.exists():
        for l in SORTIE.read_text("utf-8").splitlines():
            o = json.loads(l)
            pistes[o["id"]] = o
    deja = {cle(o["titre"], o.get("date", "")) for o in pistes.values()}
    jour = datetime.date.today().isoformat()
    for theme, groupes in REQUETES.items():
        for source, fonction in (("wellcome", wellcome), ("archive", archive)):
            for q in groupes.get(source, []):
                neuf = 0
                for o in fonction(q):
                    k = cle(o["titre"], o.get("date", ""))
                    if o["id"] in pistes or k in deja:
                        continue
                    deja.add(k)
                    pistes[o["id"]] = {**o, "theme": theme, "requete": q, "moissonne_le": jour}
                    neuf += 1
                print(f"{theme:14} {source:8} {neuf:3} {q}")
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in sorted(pistes.values(), key=lambda o: (o["theme"], o["titre"]))), "utf-8")
    print(len(pistes), "pistes")


if __name__ == "__main__":
    main()
