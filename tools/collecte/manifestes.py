"""Récupère les manifestes IIIF des sources, les normalise et les vérifie.

Sortie : public/iiif/<id>.json (allégé, lu par le lecteur du site) et
src/data/provenance.json (étiquette, licence et attribution telles que
déclarées par l'institution, date de vérification).

Usage : python tools/collecte/manifestes.py [id ...]
"""
import datetime
import json
import pathlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RACINE = pathlib.Path(__file__).resolve().parents[2]
SOURCES = json.loads((RACINE / "tools/collecte/sources.json").read_text("utf-8"))
UA = {"User-Agent": "Mozilla/5.0 IndexCollector/1.0"}


def url_manifeste(source):
    if "w" in source:
        return f"https://iiif.wellcomecollection.org/presentation/v2/{source['w']}"
    if "ia" in source:
        return f"https://iiif.archive.org/iiif/{source['ia']}/manifest.json"
    return source["m"]


def lire(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def texte(v):
    """Aplati une valeur IIIF v2 ou v3 (chaîne, liste, dictionnaire de langues)."""
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return " ; ".join(filter(None, (texte(x) for x in v)))
    if "@value" in v:
        return v["@value"]
    return " ; ".join(texte(x) for x in v.values())


def service(img):
    s = img.get("service")
    s = s[0] if isinstance(s, list) else s
    return (s.get("@id") or s.get("id")).rstrip("/") if s else None


def vues(m):
    if "sequences" in m:
        for c in m["sequences"][0]["canvases"]:
            yield texte(c.get("label")), service(c["images"][0]["resource"]), c["width"], c["height"]
    else:
        for c in m.get("items", []):
            corps = c["items"][0]["items"][0]["body"]
            yield texte(c.get("label")), service(corps), c["width"], c["height"]


def traiter(paire):
    ident, source = paire
    try:
        if "img" in source:
            return image_seule(ident, source)
        url = url_manifeste(source)
        m = lire(url)
        # Une collection (ouvrage en plusieurs volumes) renvoie vers ses manifestes.
        if m.get("@type") == "sc:Collection":
            url = m["manifests"][source.get("vol", 0)]["@id"]
            m = lire(url)
        liste = [v for v in vues(m) if v[1]]
        if not liste:
            raise ValueError("aucune vue avec service d'images")
        # Un manifeste public peut pointer vers des images à accès restreint.
        lire(liste[len(liste) // 2][1] + "/info.json")
        meta = m.get("metadata", [])
        allege = {
            "id": ident, "manifeste": url, "titre": texte(m.get("label")),
            "vues": [{"l": l, "s": s, "w": w, "h": h} for l, s, w, h in liste],
        }
        (RACINE / f"public/iiif/{ident}.json").write_text(
            json.dumps(allege, ensure_ascii=False, separators=(",", ":")), "utf-8")
        droits = m.get("license") or m.get("rights") or ""
        attribution = texte(m.get("attribution")) or texte((m.get("requiredStatement") or {}).get("value"))
        return ident, {
            "manifeste": url, "etiquette": texte(m.get("label"))[:300], "vues": len(liste),
            "licence": droits if isinstance(droits, str) else texte(droits),
            "attribution": attribution[:300],
            "metadonnees": {texte(x.get("label")): texte(x.get("value"))[:240] for x in meta[:14]},
            "verifie_le": datetime.date.today().isoformat(),
        }, None
    except Exception as e:  # noqa: BLE001 - l'échec est rapporté, pas masqué
        return ident, None, f"{type(e).__name__}: {e}"


def image_seule(ident, source):
    """Pièce Wellcome sans manifeste de présentation : une ou plusieurs images isolées."""
    vues_ = []
    for n, image in enumerate(source["img"], 1):
        s = f"https://iiif.wellcomecollection.org/image/{image}"
        info = lire(s + "/info.json")
        vues_.append({"l": str(n), "s": s, "w": info["width"], "h": info["height"]})
    url = f"{vues_[0]['s']}/info.json"
    (RACINE / f"public/iiif/{ident}.json").write_text(
        json.dumps({"id": ident, "manifeste": url, "titre": source["titre"], "vues": vues_}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return ident, {
        "manifeste": url, "etiquette": source["titre"], "vues": len(vues_), "licence": source["licence"],
        "attribution": "Wellcome Collection", "metadonnees": {}, "page": source["page"],
        "verifie_le": datetime.date.today().isoformat(),
    }, None


def main():
    choix = sys.argv[1:] or list(SOURCES)
    sortie = RACINE / "src/data/provenance.json"
    prov = json.loads(sortie.read_text("utf-8")) if sortie.exists() else {}
    echecs = 0
    with ThreadPoolExecutor(8) as pool:
        for ident, donnees, erreur in pool.map(traiter, [(i, SOURCES[i]) for i in choix]):
            if erreur:
                echecs += 1
                print("ÉCHEC", ident, erreur)
                continue
            prov[ident] = donnees
            print("ok", ident, donnees["vues"], donnees["licence"], "|", donnees["etiquette"][:90])
    sortie.write_text(json.dumps(dict(sorted(prov.items())), ensure_ascii=False, indent=1), "utf-8")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
