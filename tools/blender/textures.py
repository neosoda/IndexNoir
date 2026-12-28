"""Textures PBR du grimoire.

Le cuir et ses dorures viennent de la reliure du MS.2000 (Clavis Inferni,
Wellcome Collection, Public Domain Mark) : redressement, retrait du fermoir
photographié, puis dérivation des cartes de normales, rugosité et métal.
Laiton, tranche, papier et chêne sont procéduraux.

Usage : python tools/blender/textures.py
"""
import pathlib

import numpy as np
from PIL import Image, ImageFilter

ICI = pathlib.Path(__file__).resolve().parent
SRC, OUT = ICI / "sources", ICI / "travail"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(1564)


def flou(a, r):
    if a.ndim == 3:
        return np.stack([flou(a[..., i], r) for i in range(a.shape[2])], -1)
    lo, hi = float(a.min()), float(a.max()) + 1e-9
    im = Image.fromarray(((a - lo) / (hi - lo) * 255).astype("uint8"))
    # Flou en deux passes sur 8 bits : suffisant pour des masques et des reliefs.
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255 * (hi - lo) + lo


def rampe(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bruit(h, w, echelles, poids=None):
    """Bruit fractal lisse, somme de grilles aléatoires interpolées."""
    s = np.zeros((h, w), np.float32)
    for k, e in enumerate(echelles):
        ey, ex = e if isinstance(e, tuple) else (e, e)
        g = rng.random((max(2, int(h / ey)) + 1, max(2, int(w / ex)) + 1)).astype(np.float32)
        g[:, -1] = g[:, 0]  # raccord horizontal, les textures se répètent dans ce sens
        im = Image.fromarray(g).resize((w, h), Image.BICUBIC)
        s += np.asarray(im) * (poids[k] if poids else 1 / (k + 1))
    return (s - s.min()) / (s.max() - s.min())


def normales(h, force):
    dy, dx = np.gradient(h)
    n = np.stack([-dx * force, dy * force, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def ecrire(nom, a, mode="RGB"):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"), mode).save(OUT / nom)


def redresser(nom, coins, taille):
    """coins = HG, HD, BD, BG, en fractions de l'image."""
    im = Image.open(SRC / nom).convert("RGB")
    W, H = im.size
    p = [(x * W, y * H) for x, y in coins]
    quad = (*p[0], *p[3], *p[2], *p[1])
    return np.asarray(im.transform(taille, Image.QUAD, quad, Image.BICUBIC), np.float32) / 255


def cloner(a, y0, y1, x0, x1, dy, plume=26):
    """Recouvre une zone par le cuir situé dy lignes plus bas (le filet doré reste aligné)."""
    h, w = a.shape[:2]
    m = np.zeros((h, w), np.float32)
    m[y0:y1, x0:x1] = 1
    m = flou(m, plume)[..., None]
    m = np.clip(m * 1.6 - 0.1, 0, 1)
    return a * (1 - m) + np.roll(a, -dy, axis=0) * m


def cuir(nom, a, force=2.6):
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    r, g = a[..., 0], a[..., 1]
    fini = 1 - rampe(0.16, 0.34, flou(lum, 1.2))        # cuir encore glacé, noir
    # L'or se distingue du cuir râpé par son rapport vert/rouge plus élevé.
    dore = rampe(0.735, 0.80, g / (r + 1e-3)) * rampe(0.26, 0.38, r) * rampe(.09, .16, r - a[..., 2])
    dore = np.clip(flou(dore, 1.0) * 1.35 - 0.2, 0, 1)
    detail = flou(lum, 0.8) - flou(lum, 9)
    grain = bruit(*lum.shape, [3, 6, 14], [0.5, 0.35, 0.3])
    relief = fini * 0.55 - detail * 1.9 + grain * 0.16 - dore * 0.35 + bruit(*lum.shape, [160, 60], [1, .4]) * 0.8
    ecrire(f"{nom}_couleur.png", np.clip(a ** 0.94 * 1.08, 0, 1))
    ecrire(f"{nom}_normale.png", normales(flou(relief, 0.7), force))
    rug = 0.80 - fini * 0.30 - dore * 0.40 + (grain - 0.5) * 0.12
    ao = 1 - np.clip(-detail * 3.0, 0, 0.35)
    ecrire(f"{nom}_orm.png", np.stack([ao, rug, dore * 0.9], -1))


def plats():
    T = (1536, 2348)
    av = redresser("ms2000-plat-avant.jpg", [(.1465, .0585), (.8820, .0585), (.8880, .9490), (.1440, .9470)], T)
    h, w = av.shape[:2]
    av = cloner(av, int(.420 * h), int(.572 * h), int(.845 * w), w, int(.168 * h))
    cuir("plat_avant", av)
    ar = redresser("ms2000-plat-arriere.jpg", [(.1420, .0640), (.8790, .0650), (.8730, .9470), (.1400, .9340)], T)
    ar = cloner(ar, int(.420 * h), int(.572 * h), 0, int(.185 * w), int(.168 * h))
    cuir("plat_arriere", ar)
    dos = redresser("ms2000-dos.jpg", [(.412, .062), (.572, .062), (.576, .930), (.410, .930)], (384, 2348))
    cuir("dos", dos, 2.0)


def laiton():
    n = 512
    tache = bruit(n, n, [170, 60, 22, 8], [1, .8, .5, .3])
    raie = bruit(n, n, [(2, 160), (3, 60)], [1, .6])
    pat = (.25 + .6 * rampe(.25, .85, tache))[..., None]
    base = np.array([.60, .46, .24]) * (0.86 + 0.22 * raie[..., None])
    patine = np.array([.17, .135, .08]) * (0.8 + 0.4 * tache[..., None])
    vert = np.array([.20, .23, .17])
    piq = rampe(.70, .86, bruit(n, n, [26, 9], [1, .8]))[..., None] * .55
    c = base * (1 - pat) + patine * pat
    ecrire("laiton_couleur.png", c * (1 - piq) + vert * piq)
    ecrire("laiton_normale.png", normales(flou(tache * .5 + raie * .35 - piq[..., 0] * .5, .8), 3.0))
    ecrire("laiton_orm.png", np.stack([1 - piq[..., 0] * .4, .30 + .34 * pat[..., 0] + raie * .1, 1 - piq[..., 0] * .8], -1))


def tranche():
    """Tranche des feuillets : fines strates horizontales (v = épaisseur)."""
    h, w = 512, 1024
    strates = bruit(h, w, [(2.2, 700), (4, 240), (11, 420)], [1, .7, .8])
    salis = bruit(h, w, [(200, 160), (60, 70)], [1, .6])
    c = np.array([.70, .60, .43]) * (0.45 + 0.75 * strates[..., None])
    c = c * (1 - .25 * rampe(.45, 1, salis)[..., None])
    ecrire("tranche_couleur.png", c)
    ecrire("tranche_normale.png", normales(strates, 5.0))


def papier():
    im = Image.open(SRC / "ms4658-feuillet-blanc.jpg").convert("RGB")
    W, H = im.size
    a = np.asarray(im.crop((int(W * .16), int(H * .075), int(W * .86), int(H * .90))).resize((1024, 1577), Image.LANCZOS), np.float32) / 255
    # On retire l'ombre photographique basse fréquence, on garde taches et vergeures.
    a = a - flou(a, 120) + np.array([.835, .765, .625], np.float32)
    y, x = np.mgrid[0:1577, 0:1024]
    bord = np.minimum(np.minimum(x, 1023 - x), np.minimum(y, 1576 - y)) / 150 + bruit(1577, 1024, [190, 70, 24], [1, .6, .3]) * .9 - .35
    m = (1 - rampe(0, 1, bord))[..., None]
    a = a * (1 - m * np.array([.09, .13, .20]))
    rouss = rampe(.80, .95, bruit(1577, 1024, [34, 12], [1, .6]))[..., None]
    a = a * (1 - rouss * np.array([.05, .10, .17]))
    ecrire("papier_couleur.png", a)
    ecrire("papier_normale.png", normales(bruit(1577, 1024, [(260, 330), 120, (3, 200), 5], [2.2, .8, .05, .05]), 2.0))


def chene():
    h, w = 1536, 1536
    c, haut = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    bords = [0, 330, 715, 1090, 1536]
    for i in range(4):
        y0, y1 = bords[i], bords[i + 1]
        n = y1 - y0
        onde = bruit(n, w, [(110, 620), (46, 300)], [1, .5]) * 9
        yy = np.mgrid[0:n, 0:w][0] / 30
        cernes = .5 + .5 * np.sin((yy + onde) * 3.3 + i)
        fibre = bruit(n, w, [(2, 210), (4, 90), (1.5, 40)], [1, .7, .4])
        pores = rampe(.70, .92, bruit(n, w, [(2, 34), (2, 60)], [1, .8]))
        v = .38 + .30 * cernes * .6 + .26 * (fibre - .5) - .16 * pores
        teinte = np.array([.235, .150, .090]) * (0.85 + .3 * rng.random())
        c[y0:y1] = teinte * (0.35 + 1.25 * v[..., None])
        haut[y0:y1] = fibre * .35 - pores * .45 + cernes * .25
        d = np.minimum(np.arange(n), n - 1 - np.arange(n))[:, None]
        joint = np.exp(-(d / 3.5) ** 2)
        c[y0:y1] *= 1 - .85 * joint[..., None]
        haut[y0:y1] -= joint * 3.2
    usure = bruit(h, w, [300, 110, 40], [1, .6, .4])
    c *= (0.72 + .5 * usure)[..., None]
    ecrire("table_couleur.png", c)
    ecrire("table_normale.png", normales(flou(haut, .8), 2.2))
    ecrire("table_orm.png", np.stack([np.ones((h, w)), np.clip(.40 + .32 * usure - .1 * haut, .25, .9), np.zeros((h, w))], -1))


if __name__ == "__main__":
    for f in (plats, laiton, tranche, papier, chene):
        f()
        print(f.__name__)
    noms = ["plat_avant_couleur", "plat_avant_normale", "plat_avant_orm", "plat_arriere_couleur", "dos_couleur",
            "laiton_couleur", "tranche_couleur", "papier_couleur", "table_couleur", "table_normale"]
    p = Image.new("RGB", (2000, 1000), "#333")
    for k, n in enumerate(noms):
        im = Image.open(OUT / f"{n}.png")
        im.thumbnail((395, 495))
        p.paste(im, (k % 5 * 400, k // 5 * 500))
    p.save(OUT / "controle.jpg")
