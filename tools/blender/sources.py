"""Télécharge les photographies sources des textures (Wellcome Collection, Public Domain Mark)."""
import json
import pathlib
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parents[1]
VUES = [
    ("clavis-inferni", 0, "3000,", "ms2000-plat-avant.jpg"),
    ("clavis-inferni", 16, "3000,", "ms2000-plat-arriere.jpg"),
    ("clavis-inferni", 18, "1739,", "ms2000-dos.jpg"),
    ("clavicule-colorno", 6, "1400,", "ms4658-feuillet-blanc.jpg"),
]

if __name__ == "__main__":
    (ICI / "sources").mkdir(exist_ok=True)
    for doc, i, taille, nom in VUES:
        vue = json.loads((RACINE / f"public/iiif/{doc}.json").read_text("utf-8"))["vues"][i]
        req = urllib.request.Request(f"{vue['s']}/full/{taille}/0/default.jpg", headers={"User-Agent": "Mozilla/5.0 IndexCollector/1.0"})
        (ICI / "sources" / nom).write_bytes(urllib.request.urlopen(req, timeout=120).read())
        print(nom)
