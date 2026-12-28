"""Manifestes du lecteur pour les documents sans manifeste unique (Newberry, Library of Congress).

À lancer après acquerir.py ashley-ms5017 gyosai-hyakki-gadan.
"""
import datetime, json, urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CORPUS = RACINE / "corpus/originaux"
UA = {"User-Agent": "IndexNoir-collecte/1.0"}
PROV = RACINE / "src/data/provenance.json"


def ecrire(ident, manifeste, titre, vues, licence, attribution, page):
    (RACINE / f"public/iiif/{ident}.json").write_text(json.dumps(
        {"id": ident, "manifeste": manifeste, "titre": titre, "vues": vues}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    prov = json.loads(PROV.read_text("utf-8"))
    prov[ident] = {"manifeste": manifeste, "etiquette": titre, "vues": len(vues), "licence": licence,
                   "attribution": attribution, "metadonnees": {}, "page": page, "verifie_le": datetime.date.today().isoformat()}
    PROV.write_text(json.dumps(dict(sorted(prov.items())), ensure_ascii=False, indent=1), "utf-8")
    print(ident, len(vues), "vues")


vues = []
for f in sorted((CORPUS / "ashley-ms5017/manifestes").glob("*.json")):
    c = json.loads(f.read_text("utf-8"))["sequences"][0]["canvases"][0]
    vues.append({"l": f.stem.split("_")[-2], "s": c["images"][0]["resource"]["service"]["@id"], "w": c["width"], "h": c["height"]})
ecrire("ashley-book-magical-charms", "https://cdm17214.contentdm.oclc.org/iiif/2/nby_dig:2695/manifest.json",
       "Book of magical charms, Newberry Case MS 5017", vues, "No Copyright - United States", "Newberry Library",
       "https://collections.newberry.org/archive/-2KXJ8ZQ5AZP9.html")

notice = json.loads((CORPUS / "gyosai-hyakki-gadan/notice.json").read_text("utf-8"))
vues = []
for i, fichiers in enumerate(notice["resources"][0]["files"], 1):
    service = next(x["url"] for x in fichiers if "/full/pct:100" in x["url"]).split("/full/")[0]
    with urllib.request.urlopen(urllib.request.Request(service + "/info.json", headers=UA), timeout=60) as r:
        info = json.load(r)
    vues.append({"l": str(i), "s": service, "w": info["width"], "h": info["height"]})
ecrire("gyosai-hyakki-gadan", notice["resources"][0]["url"], "Gyōsai hyakki gadan", vues,
       "Public domain or no known copyright restrictions", "Library of Congress, Asian Division",
       "https://www.loc.gov/item/2002536031/")
