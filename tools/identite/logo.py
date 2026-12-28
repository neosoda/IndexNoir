"""Tire le logo et la favicon de la manicule (U+261E) du caractère IM Fell Double Pica (licence OFL).

Usage : python tools/identite/logo.py   (demande fonttools et brotli)
"""
import pathlib

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

R = pathlib.Path(__file__).resolve().parents[2]
f = TTFont(R / "node_modules/@fontsource/im-fell-double-pica/files/im-fell-double-pica-extra-400-normal.woff2")
gs = f.getGlyphSet()
g = gs[f.getBestCmap()[0x261E]]
b = BoundsPen(gs)
g.draw(b)
x0, y0, x1, y1 = b.bounds
L = 200
e = L / (x1 - x0)
p = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
g.draw(TransformPen(p, Transform(e, 0, 0, -e, -x0 * e, y1 * e)))
chemin, h = p.getCommands(), round((y1 - y0) * e, 1)
(R / "src/data/manicule.json").write_text(f'{{"viewBox":"0 0 {L} {h}","d":"{chemin}"}}', "utf-8")
c = 256
s = .98
favicon = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {c} {c}"><rect width="{c}" height="{c}" fill="#0C0D0E"/><path transform="translate({(c - L * s) / 2:.1f} {(c - h * s) / 2:.1f}) scale({s})" fill="#E4D8C0" d="{chemin}"/></svg>'
(R / "public/favicon.svg").write_text(favicon, "utf-8")
print(L, h, len(chemin))
