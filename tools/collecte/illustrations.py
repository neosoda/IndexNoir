"""Rapatrie les images choisies dans illustrations.json et les convertit en WebP.

Usage : python tools/collecte/illustrations.py [filtre]
Produit : public/img/{d,e,o,p}/*.webp (grande) et *-s.webp (vignette),
          src/data/images.json (dimensions, source, crédit),
          src/data/objets-met.json (métadonnées du Met, CC0).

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


def gravure(t):
    nom, g = t
    v = vues("dictionnaire-infernal")[g["vue"]]
    x, y, w, h = (round(c * 100, 3) for c in g["cadre"])
    im = Image.open(io.BytesIO(lire(f"{v['s']}/pct:{x},{y},{w},{h}/max/0/default.jpg"))).convert("L")
    a = np.asarray(im).astype(float)
    papier, encre = np.percentile(a, 88), np.percentile(a, 2)
    alpha = np.clip((papier - 14 - a) / max(1, papier - 14 - encre), 0, 1) ** 0.85
    rgba = np.zeros((*a.shape, 4), np.uint8)
    rgba[..., :3] = (22, 18, 15)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    im.thumbnail((760, 840), Image.LANCZOS)
    ecrire(f"e/{nom}", im, doc="dictionnaire-infernal", vue=g["vue"])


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
taches += [(detail, t) for t in CHOIX["met_details"].items()]
taches += [(objet, t) for t in CHOIX["met"].items()] + [(portrait, t) for t in CHOIX["wellcome"].items()]
if FILTRE == "manquantes":
    pre = {document: lambda t: f"d/{t[0]}-{t[1]}", gravure: lambda t: f"e/{t[0]}", objet: lambda t: f"o/{t[0]}", detail: lambda t: f"o/{t[0]}", portrait: lambda t: f"p/{t[0]}"}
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
