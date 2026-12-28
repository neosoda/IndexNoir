"""Assemble une planche-contact numérotée d'un document IIIF pour choisir des vues.

Usage : python tools/collecte/planche_contact.py <id> <sortie.jpg> [debut fin pas] [colonnes largeur]
"""
import io
import json
import pathlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

RACINE = pathlib.Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 IndexCollector/1.0"}


def vignette(args):
    i, vue, larg = args
    # Wellcome n'accepte que certaines tailles rapides : on demande une largeur simple.
    url = f"{vue['s']}/full/{larg},/0/default.jpg"
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return i, Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception:  # noqa: BLE001
            continue
    return i, None


def main():
    ident, sortie = sys.argv[1:3]
    n = [int(x) for x in sys.argv[3:]]
    vues = json.loads((RACINE / f"public/iiif/{ident}.json").read_text("utf-8"))["vues"]
    debut, fin, pas = (n + [0, len(vues), 1])[:3] if len(n) >= 3 else (0, len(vues), max(1, len(vues) // 60 + 1))
    cols, larg = (n[3], n[4]) if len(n) >= 5 else (12, 150)
    lot = [(i, vues[i], larg) for i in range(debut, min(fin, len(vues)), pas)]
    with ThreadPoolExecutor(12) as pool:
        images = [(i, im) for i, im in pool.map(vignette, lot) if im]
    haut = max(int(im.height * larg / im.width) for _, im in images)
    haut = min(haut, int(larg * 1.7))
    lignes = -(-len(images) // cols)
    planche = Image.new("RGB", (cols * larg, lignes * haut), "#222")
    d = ImageDraw.Draw(planche)
    for k, (i, im) in enumerate(images):
        im.thumbnail((larg, haut))
        x, y = k % cols * larg, k // cols * haut
        planche.paste(im, (x, y))
        d.rectangle([x, y, x + 26, y + 12], fill="#000")
        d.text((x + 2, y), str(i), fill="#fff")
    planche.save(sortie, quality=80)
    print(ident, len(images), planche.size)


if __name__ == "__main__":
    main()
