"""Réduit les couches Natural Earth 1:50m (domaine public) pour l'atlas.

Usage : python -I fond_carte.py <dossier contenant les .geojson> <public/atlas/monde.json>
Source : https://github.com/nvkelso/natural-earth-vector (terres, lacs, fleuves). Sans frontières : elles seraient anachroniques.
"""
import json, sys
from pathlib import Path

W, S, E, N = -100, 0, 75, 74
src, dst = Path(sys.argv[1]), Path(sys.argv[2])


def simplifier(pts, tol=0.02):
    out = []
    for p in pts:
        q = [round(p[0], 2), round(p[1], 2)]
        if not out or abs(q[0] - out[-1][0]) + abs(q[1] - out[-1][1]) > tol:
            out.append(q)
    return out


def dedans(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return max(xs) >= W and min(xs) <= E and max(ys) >= S and min(ys) <= N


def anneaux(g):
    c = g["coordinates"]
    return {"Polygon": c, "LineString": [c], "MultiLineString": c}.get(g["type"]) or [r for p in c for r in p]


def polygones(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]


sortie = {}
for nom, fichier in (("terres", "ne_50m_land"), ("lacs", "ne_50m_lakes")):
    ps = []
    for f in json.loads((src / f"{fichier}.geojson").read_text("utf8"))["features"]:
        for p in polygones(f["geometry"]):
            rs = [simplifier(r) for r in p if dedans(r)]
            if rs and len(rs[0]) > 3:
                ps.append(rs)
    sortie[nom] = {"type": "MultiPolygon", "coordinates": ps}
ls = []
for f in json.loads((src / "ne_50m_rivers_lake_centerlines.geojson").read_text("utf8"))["features"]:
    if f["geometry"] and f["properties"].get("scalerank", 9) <= 6:
        ls += [s for r in anneaux(f["geometry"]) if dedans(r) and len(s := simplifier(r)) > 1]
sortie["fleuves"] = {"type": "MultiLineString", "coordinates": ls}
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps(sortie, separators=(",", ":")), "utf8")
print(dst.stat().st_size // 1024, "Ko")
