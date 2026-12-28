"""Rapatrie les images choisies dans illustrations.json et les convertit en WebP.

Usage : python tools/collecte/illustrations.py [filtre]
Produit : public/img/{d,e,o,p}/*.webp (grande) et *-s.webp (vignette),
          src/data/images.json (dimensions, source, crédit),
          src/data/objets-met.json (métadonnées du Met, CC0).

Pour les entités sans gravure : sceaux de la Goetia et caractères de l'Arbatel (e/),
extraits du Livre d'Hénoch de 1906 (x/, la vignette montre le nom seul). Les sceaux des
esprits qui ont déjà une gravure et les seconds sceaux sont sous s/.

Les gravures du Dictionnaire infernal sont détourées en encre sur fond transparent :
le papier du site remplace celui du scan, le trait n'est pas redessiné.
"""
import io, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
IMG = RACINE / "public/img"
UA = {"User-Agent": "Mozilla/5.0 IndexCollector/1.0"}
CHOIX = json.loads((Path(__file__).parent / "illustrations.json").read_text("utf-8"))
FILTRE = sys.argv[1] if len(sys.argv) > 1 else ""
F_IMAGES = RACINE / "src/data/images.json"
images = json.loads(F_IMAGES.read_text("utf-8")) if F_IMAGES.exists() else {}
F_MET = RACINE / "src/data/objets-met.json"
met = json.loads(F_MET.read_text("utf-8")) if F_MET.exists() else {}


def lire(url, essais=6):
    for n in range(essais):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read()
        except Exception as e:  # les serveurs IIIF renvoient des 502 passagers
            err = e
            time.sleep(1 + n)
    raise RuntimeError(f"{url} : {err}")


def ecrire(cle, im, **infos):
    dest = IMG / f"{cle}.webp"
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.thumbnail((1500, 1900), Image.LANCZOS)
    # alpha_quality réduit : pour les gravures détourées, tout le poids est dans la couche alpha
    im.save(dest, quality=76, method=6, alpha_quality=55)
    petite = im.copy()
    petite.thumbnail((560, 760), Image.LANCZOS)
    petite.save(IMG / f"{cle}-s.webp", quality=74, method=6, alpha_quality=55)
    images[cle] = {"l": im.width, "h": im.height, "ls": petite.width, "hs": petite.height, **infos}


def vues(doc):
    return json.loads((RACINE / f"public/iiif/{doc}.json").read_text("utf-8"))["vues"]


def document(t):
    doc, i = t
    v = vues(doc)[i]
    large = min(1500, v["w"] or 1500)
    im = Image.open(io.BytesIO(lire(f"{v['s']}/full/{large},/0/default.jpg"))).convert("RGB")
    ecrire(f"d/{doc}-{i}", im, doc=doc, vue=i)


def region(doc, vue, cadre, taille="max"):
    v = vues(doc)[vue]
    x, y, w, h = (round(c * 100, 3) for c in cadre)
    return Image.open(io.BytesIO(lire(f"{v['s']}/pct:{x},{y},{w},{h}/{taille}/0/default.jpg")))


def detourer(im):
    """Encre sur fond transparent : le papier du site remplace celui du scan."""
    a = np.asarray(im.convert("L")).astype(float)
    papier, encre = np.percentile(a, 88), np.percentile(a, 2)
    alpha = np.clip((papier - 14 - a) / max(1, papier - 14 - encre), 0, 1) ** 0.85
    rgba = np.zeros((*a.shape, 4), np.uint8)
    rgba[..., :3] = (22, 18, 15)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def gravure(t):
    nom, g = t
    im = detourer(region("dictionnaire-infernal", g["vue"], g["cadre"]))
    im.thumbnail((760, 840), Image.LANCZOS)
    ecrire(f"e/{nom}", im, doc="dictionnaire-infernal", vue=g["vue"])


def sans_filets(alpha):
    """Efface les restes de filets de la grille : des composantes très hautes et très étroites."""
    h, w = alpha.shape
    reste = set(zip(*(v.tolist() for v in np.nonzero(alpha > 20))))
    while reste:
        pile = [reste.pop()]
        groupe = list(pile)
        while pile:
            y, x = pile.pop()
            for v in [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]:
                if v in reste:
                    reste.remove(v)
                    pile.append(v)
                    groupe.append(v)
        ys, xs = zip(*groupe)
        if max(xs) - min(xs) < w * 0.08 and max(ys) - min(ys) > h * 0.3 and (max(xs) < w * 0.12 or min(xs) > w * 0.88):
            alpha[ys, xs] = 0


def sceau(t):
    """Une case des planches de la Goetia, limitée au cercle : le numéro de la case reste dehors."""
    nom, g = t
    rgba = np.asarray(detourer(region("goetia-1916", g["vue"], g["cadre"]))).copy()
    sans_filets(rgba[..., 3])
    a = rgba[..., 3] > 128
    h, w = a.shape
    xs = np.where(a[int(h * 0.45):int(h * 0.55)].any(0))[0]
    ys = np.where(a[:, int(w * 0.45):int(w * 0.55)].any(1))[0]
    cx, cy = (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2
    r = max(xs[-1] - xs[0], ys[-1] - ys[0]) / 2 + 3
    yy, xx = np.mgrid[:h, :w]
    rgba[(xx - cx) ** 2 + (yy - cy) ** 2 > r * r, 3] = 0
    im = Image.fromarray(rgba, "RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((760, 760), Image.LANCZOS)
    # un nom avec « / » est déjà une clé : second sceau, ou sceau d'un esprit qui a sa gravure
    ecrire(nom if "/" in nom else f"e/{nom}", im, doc="goetia-1916", vue=g["vue"])


def caractere(t):
    nom, g = t
    im = detourer(region("arbatel-1575", g["vue"], g["cadre"]))
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox())
    im.thumbnail((760, 760), Image.LANCZOS)
    ecrire(f"e/{nom}", im, doc="arbatel-1575", vue=g["vue"])


def extrait(t):
    """Passage où le nom est imprimé, non retouché. `mot` situe le nom dans le passage."""
    nom, g = t
    im = region("livre-henoch-martin", g["vue"], g["cadre"]).convert("RGB")
    infos = {"doc": "livre-henoch-martin", "vue": g["vue"]}
    if "mot" not in g:  # nom coupé en fin de ligne : la vignette montre les deux lignes
        ecrire(f"x/{nom}", im, **infos)
        return
    x, y, w, h = g["cadre"]
    mx, my, mw, mh = g["mot"]
    mot = [round((mx - x) / w, 4), round((my - y) / h, 4), round(mw / w, 4), round(mh / h, 4)]
    ecrire(f"x/{nom}", im, mot=mot, **infos)
    petite = region("livre-henoch-martin", g["vue"], g["mot"]).convert("RGB")
    petite.thumbnail((560, 760), Image.LANCZOS)
    petite.save(IMG / f"x/{nom}-s.webp", quality=82, method=6)
    images[f"x/{nom}"].update(ls=petite.width, hs=petite.height)


CHAMPS = ("objectID accessionNumber title objectName culture period artistDisplayName objectDate medium dimensions "
          "department creditLine objectURL isPublicDomain geographyType country region city excavation").split()


def objet(t):
    nom, oid = t
    o = json.loads(lire(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}"))
    assert o["isPublicDomain"] and o["primaryImage"], nom
    met[nom] = {k: o[k] for k in CHAMPS if o.get(k)}
    im = Image.open(io.BytesIO(lire(o["primaryImage"].replace(" ", "%20")))).convert("RGB")
    ecrire(f"o/{nom}", im, doc=nom, source=o["objectURL"])


def detail(t):
    """Partie d'une vue complémentaire du Met, pour un objet illisible en entier."""
    nom, d = t
    o = json.loads(lire(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{CHOIX['met'][d['objet']]}"))
    assert o["isPublicDomain"], nom
    im = Image.open(io.BytesIO(lire(o["additionalImages"][d["n"]].replace(" ", "%20")))).convert("RGB")
    x, y, w, h = d["cadre"]
    im = im.crop((round(x * im.width), round(y * im.height), round((x + w) * im.width), round((y + h) * im.height)))
    ecrire(f"o/{nom}", im, doc=d["objet"], source=o["objectURL"])


def portrait(t):
    nom, ident = t
    im = Image.open(io.BytesIO(lire(f"https://iiif.wellcomecollection.org/image/{ident}/full/1200,/0/default.jpg"))).convert("RGB")
    ecrire(f"p/{nom}", im, source=f"https://iiif.wellcomecollection.org/image/{ident}/info.json",
           credit="Wellcome Collection, domaine public")


taches = [(document, (d, i)) for d, l in CHOIX["documents"].items() for i in l]
taches += [(gravure, t) for t in CHOIX["gravures_dictionnaire_infernal"].items()]
for f, section in ((sceau, "sceaux"), (caractere, "caracteres"), (extrait, "extraits"), (sceau, "sceaux_complements")):
    taches += [(f, t) for t in CHOIX[section].items()]
taches += [(detail, t) for t in CHOIX["met_details"].items()]
taches += [(objet, t) for t in CHOIX["met"].items()] + [(portrait, t) for t in CHOIX["wellcome"].items()]
if FILTRE == "manquantes":
    pre = {document: lambda t: f"d/{t[0]}-{t[1]}", gravure: lambda t: f"e/{t[0]}", objet: lambda t: f"o/{t[0]}", detail: lambda t: f"o/{t[0]}", portrait: lambda t: f"p/{t[0]}",
           sceau: lambda t: t[0] if "/" in t[0] else f"e/{t[0]}", caractere: lambda t: f"e/{t[0]}", extrait: lambda t: f"x/{t[0]}"}
    taches = [(f, t) for f, t in taches if pre[f](t) not in images]
elif FILTRE:
    taches = [(f, t) for f, t in taches if FILTRE in str(t)]


def executer(x):
    try:
        x[0](x[1])
        return None
    except Exception as e:
        return f"ÉCHEC {x[1]} : {e}"


with ThreadPoolExecutor(12) as pool:
    for r in pool.map(executer, taches):
        if r:
            print(r)
F_IMAGES.write_text(json.dumps(dict(sorted(images.items())), ensure_ascii=False, indent=1), "utf-8")
F_MET.write_text(json.dumps(dict(sorted(met.items())), ensure_ascii=False, indent=1), "utf-8")
print(len(images), "images ;", sum(f.stat().st_size for f in IMG.rglob("*.webp")) // 1024, "Ko")
