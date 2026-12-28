"""Modèle 3D du grimoire et de son décor, construit sans interface (module bpy).

  python tools/blender/grimoire.py glb       exporte travail/grimoire.glb
  python tools/blender/grimoire.py fond      rend le plan de fond (rayonnages)
  python tools/blender/grimoire.py portrait  rend le livre fermé (repli sans WebGL)

Repère Blender : x vers la gouttière, y vers la tête du livre, z vers le haut.
Le corps d'ouvrage est cinématique : chaque feuillet suit un arc centré sur
une charnière puis une droite. La même formule est reprise côté navigateur
(src/scripts/scene/feuillets.ts) pour animer l'ouverture.
"""
import math
import pathlib
import random
import sys

import bpy  # bpy d'abord : bmesh et mathutils n'existent qu'une fois le module chargé
import bmesh
from mathutils import Matrix, Vector, noise

ICI = pathlib.Path(__file__).resolve().parent
T_ = ICI / "travail"

L_PAGE, H_PAGE = 1.0, 1.53       # feuillet
L_PLAT, H_PLAT = 1.06, 1.62      # plat (débord de chasse compris)
EP_CORPS, EP_PLAT = 0.24, 0.034  # épaisseurs
random.seed(1564)


def vider():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def image(nom, donnees=False):
    im = bpy.data.images.load(str(T_ / nom), check_existing=True)
    if donnees:
        im.colorspace_settings.name = "Non-Color"
    return im


def matiere(nom, base, orm=True, normale=True, teinte=None, force=1.0, rug=0.7, metal=0.0):
    m = bpy.data.materials.get(nom)
    if m:
        return m
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rug, metal
    if base is None:
        p.inputs["Base Color"].default_value = (*teinte, 1)
        return m
    t = n.new("ShaderNodeTexImage")
    t.image = image(f"{base}_couleur.png")
    if teinte:
        mix = n.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        mix.inputs[7].default_value = (*teinte, 1)
        l.new(t.outputs["Color"], mix.inputs[6])
        l.new(mix.outputs[2], p.inputs["Base Color"])
    else:
        l.new(t.outputs["Color"], p.inputs["Base Color"])
    if orm:
        o = n.new("ShaderNodeTexImage")
        o.image = image(f"{base}_orm.png", True)
        s = n.new("ShaderNodeSeparateColor")
        l.new(o.outputs["Color"], s.inputs["Color"])
        l.new(s.outputs["Green"], p.inputs["Roughness"])
        l.new(s.outputs["Blue"], p.inputs["Metallic"])
    if normale:
        t2 = n.new("ShaderNodeTexImage")
        t2.image = image(f"{base}_normale.png", True)
        nm = n.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = force
        l.new(t2.outputs["Color"], nm.inputs["Color"])
        l.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


def objet(nom, bm, mats, parent=None, lisse=True, pos=(0, 0, 0)):
    me = bpy.data.meshes.new(nom)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if lisse:
        me.shade_smooth()
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    if parent:
        o.parent = parent
    return o


def vide(nom, pos=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(nom, None)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = pos, parent
    return o


def boite(bm, c, d, biseau=0.0, seg=2):
    """Ajoute un pavé biseauté au bmesh ; renvoie ses sommets."""
    r = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*d, 1)))
    if biseau:
        ar = list({e for v in r["verts"] for e in v.link_edges})
        r = bmesh.ops.bevel(bm, geom=ar, offset=biseau, segments=seg, profile=0.6, affect="EDGES")
    return r["verts"]


def uv_boite(bm, ech=1.0, dec=(0, 0)):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for lo in f.loops:
            x, y, z = lo.vert.co
            a = (x, y) if abs(n.z) >= max(abs(n.x), abs(n.y)) else ((y, z) if abs(n.x) > abs(n.y) else (x, z))
            lo[uv].uv = (a[0] * ech + dec[0], a[1] * ech + dec[1])


# ---------------------------------------------------------------- le livre

def plat(nom, dessus, parent=None):
    """Plat de reliure ; origine sur la charnière, face extérieure vers +z si dessus."""
    bm = bmesh.new()
    nx, ny = 34, 52
    x0 = 0.012
    s = 1 if dessus else -1
    grille = {}
    for face in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                u, v = i / nx, j / ny
                x = x0 + u * (L_PLAT - x0)
                y = (v - .5) * H_PLAT
                # Coins usés : le contour rentre légèrement près des angles.
                cx, cy = max(0, u - .93) / .07, max(0, abs(v - .5) * 2 - .95) / .05
                usure = .022 * cx * cy
                x -= usure
                y -= math.copysign(usure, v - .5)
                x += .004 * noise.noise((0, y * 4, s * 3.1)) * u
                y += .004 * noise.noise((x * 4, 1.7, s)) * abs(v - .5) * 2
                bord = min(u * (L_PLAT - x0), L_PLAT - x0 - u * (L_PLAT - x0), v * H_PLAT, H_PLAT - v * H_PLAT)
                arrondi = .013 * (1 - min(1, bord / .02)) ** 2
                voile = .0045 * noise.noise((x * 1.3, y * 1.1, s * 5)) + .007 * (u ** 3) * (abs(v - .5) * 2) ** 2
                z = (EP_PLAT - arrondi if face else arrondi * .6) + voile
                grille[face, i, j] = bm.verts.new((x, y, z * s))
    uv = bm.loops.layers.uv.verify()

    def quad(a, b, c, d, mat):
        f = bm.faces.new((a, b, c, d) if dessus else (d, c, b, a))
        f.material_index = mat

    for i in range(nx):
        for j in range(ny):
            quad(grille[1, i, j], grille[1, i + 1, j], grille[1, i + 1, j + 1], grille[1, i, j + 1], 0)
            quad(grille[0, i, j + 1], grille[0, i + 1, j + 1], grille[0, i + 1, j], grille[0, i, j], 1)
    for i in range(nx):
        quad(grille[0, i, 0], grille[0, i + 1, 0], grille[1, i + 1, 0], grille[1, i, 0], 0)
        quad(grille[1, i, ny], grille[1, i + 1, ny], grille[0, i + 1, ny], grille[0, i, ny], 0)
    for j in range(ny):
        quad(grille[0, nx, j], grille[0, nx, j + 1], grille[1, nx, j + 1], grille[1, nx, j], 0)
        quad(grille[1, 0, j], grille[1, 0, j + 1], grille[0, 0, j + 1], grille[0, 0, j], 0)
    for f in bm.faces:
        for lo in f.loops:
            u, v = lo.vert.co.x / L_PLAT, lo.vert.co.y / H_PLAT + .5
            if abs(f.normal.z) < .3:
                u, v = .02 + u * .96, .01 + v * .98
            lo[uv].uv = (u if dessus else 1 - u, v)
    base = "plat_avant" if dessus else "plat_arriere"
    return objet(nom, bm, [matiere(base, base, force=1.15), matiere("garde", "papier", orm=False, teinte=(.62, .52, .40), rug=.92)], parent)


NERFS = [.835, .675, .515, .355, .205]


def dos():
    """Dos arrondi à nerfs ; origine sur la charnière du plat arrière, épaisseur selon +z."""
    bm = bmesh.new()
    na, ny = 26, 200
    g = {}
    for cote in (0, 1):
        for i in range(na + 1):
            a = i / na
            for j in range(ny + 1):
                v = j / ny
                y = (v - .5) * (H_PLAT - .012)
                ang = math.pi * a
                r = .052 * math.sin(ang) ** .8 if 0 < a < 1 else 0
                bosse = sum(math.exp(-((v - n) / .0085) ** 2) for n in NERFS)
                r += .017 * bosse * math.sin(ang) ** .35 if 0 < a < 1 else 0
                r += .006 * math.exp(-((v - .5) / .5) ** 8 * 0) * noise.noise((a * 2, y * 5, 2)) * math.sin(ang)
                coiffe = max(0, abs(v - .5) * 2 - .97) / .03
                r -= .010 * coiffe ** 2 * math.sin(ang)
                z = -EP_PLAT + a * (EP_CORPS + 2 * EP_PLAT)
                x = -r + (.014 if a in (0, 1) else 0)
                g[cote, i, j] = bm.verts.new((x + cote * .010, y, z))
    uv = bm.loops.layers.uv.verify()
    for i in range(na):
        for j in range(ny):
            bm.faces.new((g[0, i, j], g[0, i + 1, j], g[0, i + 1, j + 1], g[0, i, j + 1]))
            f = bm.faces.new((g[1, i, j + 1], g[1, i + 1, j + 1], g[1, i + 1, j], g[1, i, j]))
            f.material_index = 1
    for i in range(na):
        bm.faces.new((g[1, i, 0], g[1, i + 1, 0], g[0, i + 1, 0], g[0, i, 0]))
        bm.faces.new((g[0, i, ny], g[0, i + 1, ny], g[1, i + 1, ny], g[1, i, ny]))
    for f in bm.faces:
        for lo in f.loops:
            c = lo.vert.co
            lo[uv].uv = (1 - (c.z + EP_PLAT) / (EP_CORPS + 2 * EP_PLAT), c.y / H_PLAT + .5)
    o = objet("dos", bm, [matiere("dos", "dos", force=1.1), matiere("garde", "papier", orm=False, teinte=(.62, .52, .40), rug=.92)])

    # Tranchefiles : fil bicolore cousu en tête et en queue.
    for sgn, nom in ((1, "tranchefile_tete"), (-1, "tranchefile_queue")):
        bm = bmesh.new()
        n = 30
        for k in range(n):
            z = .012 + (EP_CORPS - .024) * (k + .5) / n
            m = Matrix.Translation((.006 - .010 * math.sin(math.pi * (k + .5) / n), sgn * (H_PAGE / 2 + .004), z)) @ Matrix.Rotation(.5, 4, "X") @ Matrix.Diagonal((.013, .011, EP_CORPS / n * .62, 1))
            r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=1, matrix=m)
            for f in {f for v in r["verts"] for f in v.link_faces}:
                f.material_index = k % 2
        objet(nom, bm, [matiere("fil_bordeaux", None, teinte=(.10, .018, .022), rug=.85), matiere("fil_ecru", None, teinte=(.46, .38, .25), rug=.85)], o)
    return o


def rivet(bm, x, y, z, s=1, r=.0095):
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=r, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((1, 1, .5 * s, 1)))


def fermoirs(p_avant, p_arriere):
    lt = matiere("laiton", "laiton", force=.8)
    haut = EP_CORPS + 2 * EP_PLAT
    for k, y in (("haut", .43), ("bas", -.43)):
        bm = bmesh.new()
        boite(bm, (L_PLAT - .070, 0, EP_PLAT + .008), (.150, .150, .010), .003)
        boite(bm, (L_PLAT - .070, .066, EP_PLAT + .0135), (.140, .004, .004), .001, 1)
        boite(bm, (L_PLAT - .070, -.066, EP_PLAT + .0135), (.140, .004, .004), .001, 1)
        for dx in (-.115, -.028):
            for dy in (-.045, .045):
                rivet(bm, L_PLAT + dx, dy, EP_PLAT + .013)
        for dy in (-.056, .056):  # charnons
            bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=.0135, radius2=.0135, depth=.036,
                                  matrix=Matrix.Translation((L_PLAT + .010, dy, EP_PLAT)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        uv_boite(bm, 2.6, (y, .3))
        objet(f"platine_{k}", bm, [lt], p_avant, pos=(0, y, 0))

        # Bras articulé : ajouré comme celui du MS.2000, recourbé sous le plat arrière.
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=.0125, radius2=.0125, depth=.072, matrix=Matrix.Rotation(math.pi / 2, 4, "X"))
        ep, lar, lon = .009, .072, haut - .004
        x = .014
        boite(bm, (x, 0, -.045), (ep, lar, .080), .002)
        boite(bm, (x, 0, -lon + .030), (ep, lar, .052), .002)
        for sg in (-1, 1):
            boite(bm, (x, sg * (lar / 2 - .009), -lon / 2), (ep, .018, lon - .06), .002)
        boite(bm, (x - .012, 0, -lon + .006), (.030, lar, ep), .002)
        for v in bm.verts:
            v.co.y *= 1 + .14 * math.cos(v.co.z / lon * math.pi * 2)
        uv_boite(bm, 2.6, (.4, y))
        objet(f"fermoir_{k}", bm, [lt], p_avant, pos=(L_PLAT + .010, y, EP_PLAT))

        bm = bmesh.new()  # contre-platine et ergot, sous le plat arrière
        boite(bm, (L_PLAT - .062, 0, -EP_PLAT - .006), (.130, .110, .009), .003)
        boite(bm, (L_PLAT + .004, 0, -EP_PLAT * .5), (.012, .038, .020), .003)
        for dx in (-.100, -.030):
            rivet(bm, L_PLAT + dx, 0, -EP_PLAT - .011, -1)
        uv_boite(bm, 2.6, (.1, y))
        objet(f"ergot_{k}", bm, [lt], p_arriere, pos=(0, y, 0))


def corps_ferme():
    """Corps d'ouvrage fermé, cahier par cahier (rendus Cycles uniquement)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    n, segs = 46, 40
    for k in range(n):
        z0, z1 = EP_CORPS * k / n, EP_CORPS * (k + .93) / n
        dx = L_PAGE - .012 * random.random() - .010 * abs(2 * k / n - 1) ** 2 * 0
        dy = .005 * random.random()
        cols = []
        for j in range(segs + 1):
            y = (j / segs - .5) * (H_PAGE - 2 * dy)
            x = dx + .006 * noise.noise((k * .9, y * 7, 0)) + .003 * noise.noise((k * 3.1, y * 30, 4))
            on = .0022 * noise.noise((k * .35, y * 3.5, 9))
            cols.append([bm.verts.new((a, y, z + on)) for a, z in ((.004, z0), (x, z0), (x, z1), (.004, z1))])
        for a, b in zip(cols, cols[1:]):
            for i in range(4):
                f = bm.faces.new((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]))
                f.material_index = 0 if i == 1 else 1
        bm.faces.new(cols[0][::-1]); bm.faces.new(cols[-1])
    bm.normal_update()
    for f in bm.faces:
        for lo in f.loops:
            c = lo.vert.co
            lo[uv].uv = ((c.y if abs(f.normal.x) > .5 else c.x) / 1.53 + .5, c.z / EP_CORPS)
    t = matiere("tranche", "tranche", orm=False, rug=.95, force=.7)
    return objet("corps", bm, [t, t], lisse=False)


def livre():
    av = plat("plat_avant", True)
    ar = plat("plat_arriere", False)
    av.location.z = EP_CORPS
    d = dos()
    fermoirs(av, ar)
    return av, ar, d


# ---------------------------------------------------------------- le décor

def livre_clos(nom, l, h, e, teinte, pos, rot, nerfs=4, ech=None):
    """Volume relié simple, d'un seul tenant, pour les piles et les rayonnages."""
    bm = bmesh.new()
    boite(bm, (l / 2, 0, e - .012), (l, h, .024), .008)
    boite(bm, (l / 2, 0, .012), (l, h, .024), .008)
    na, ny = 10, 60
    g = [[None] * (ny + 1) for _ in range(na + 1)]
    for i in range(na + 1):
        for j in range(ny + 1):
            a, v = i / na, j / ny
            b = sum(math.exp(-((v - (n + 1) / (nerfs + 1)) / .012) ** 2) for n in range(nerfs))
            s = math.sin(math.pi * a)
            g[i][j] = bm.verts.new((-.16 * e * s - .012 * b * s ** .4 + .004, (v - .5) * h, a * e))
    for i in range(na):
        for j in range(ny):
            bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    n0 = len(bm.faces)
    boite(bm, (l / 2 - .01, 0, e / 2), (l - .035, h - .05, e - .045))
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    for i, f in enumerate(bm.faces):
        page = i >= n0
        f.material_index = 1 if page else 0
        for lo in f.loops:
            x, y, z = lo.vert.co
            if page:
                lo[uv].uv = ((y if abs(f.normal.x) > .5 else x) * .7, z / e)
            elif abs(f.normal.z) > .5:
                lo[uv].uv = (1 - x / l, y / h + .5)
            else:
                lo[uv].uv = (.12 + z / e * .1, y / h + .5)
    m = matiere(f"cuir_{nom}", "plat_arriere", teinte=teinte, orm=False, rug=.62)
    o = objet(nom, bm, [m, matiere("tranche", "tranche", orm=False, rug=.95, force=.7)], pos=pos)
    o.rotation_euler = rot
    return o


def loupe(pos, rot):
    lt = matiere("laiton", "laiton", force=.8)
    bois = matiere("ebene", None, teinte=(.018, .011, .008), rug=.32)
    bm = bmesh.new()
    R, r, n, m = .165, .011, 56, 10
    an = [[bm.verts.new(((R + r * 1.0 * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), 1.7 * r * math.sin(b)))
           for b in (2 * math.pi * j / m for j in range(m))] for a in (2 * math.pi * i / n for i in range(n))]
    for i in range(n):
        for j in range(m):
            bm.faces.new((an[i][j], an[(i + 1) % n][j], an[(i + 1) % n][(j + 1) % m], an[i][(j + 1) % m]))
    for x0, x1, r0, r1 in ((R, R + .055, .0125, .0125), (R + .055, R + .068, .021, .021)):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r0, radius2=r1, depth=x1 - x0,
                              matrix=Matrix.Translation(((x0 + x1) / 2, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    uv_boite(bm, 2)
    base = objet("loupe", bm, [lt], pos=pos)
    base.rotation_euler = rot
    bm = bmesh.new()
    prof = [(0, .019), (.02, .0225), (.06, .019), (.14, .0215), (.22, .0265), (.265, .024), (.285, .012), (.29, .0)]
    x0 = R + .068
    anneaux = [[bm.verts.new((x0 + x, q * math.cos(a), q * math.sin(a))) for a in (2 * math.pi * i / 20 for i in range(20))] for x, q in prof]
    for a, b in zip(anneaux, anneaux[1:]):
        for i in range(20):
            bm.faces.new((a[i], b[i], b[(i + 1) % 20], a[(i + 1) % 20]))
    objet("loupe_manche", bm, [bois], base)
    bm = bmesh.new()
    nr = 7
    c = bm.verts.new((0, 0, .013))
    rings = [[bm.verts.new((R * k / nr * math.cos(a), R * k / nr * math.sin(a), .013 * (1 - (k / nr) ** 2))) for a in (2 * math.pi * i / 40 for i in range(40))] for k in range(1, nr + 1)]
    for i in range(40):
        bm.faces.new((c, rings[0][i], rings[0][(i + 1) % 40]))
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((a[i], b[i], b[(i + 1) % 40], a[(i + 1) % 40]))
    v = matiere("verre", None, teinte=(.9, .92, .88), rug=.03)
    v.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .045
    v.surface_render_method = "BLENDED"
    objet("loupe_verre", bm, [v], base)


def bougeoir(pos):
    lt = matiere("laiton", "laiton", force=.8)
    cire = matiere("cire", None, teinte=(.55, .45, .28), rug=.45)
    bm = bmesh.new()
    prof = [(.0, .0), (.21, .0), (.215, .012), (.19, .022), (.13, .032), (.06, .05), (.035, .08), (.028, .13), (.046, .16), (.05, .18), (.03, .20),
            (.024, .30), (.030, .33), (.055, .36), (.095, .372), (.098, .382), (.05, .385), (.046, .44), (.052, .45), (.040, .452), (.0, .44)]
    n = 40
    an = [[bm.verts.new((q * math.cos(a), q * math.sin(a), z)) for a in (2 * math.pi * i / n for i in range(n))] for q, z in prof if q or z != .0]
    for a, b in zip(an, an[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    uv_boite(bm, 2)
    base = objet("bougeoir", bm, [lt], pos=pos)
    bm = bmesh.new()
    n = 28
    an = []
    for k in range(17):
        z = .43 + .40 * k / 16
        an.append([])
        for i in range(n):
            a = 2 * math.pi * i / n
            q = .037 + .004 * noise.noise((math.cos(a) * 2, math.sin(a) * 2, z * 3))
            coul = max(0, noise.noise((math.cos(a) * 1.6 + 3, math.sin(a) * 1.6, .3))) * .018 * (k / 16) ** .5
            bord = .010 * noise.noise((math.cos(a) * 1.4, math.sin(a) * 1.4, 7)) if k == 16 else 0
            an[-1].append(bm.verts.new(((q + coul) * math.cos(a), (q + coul) * math.sin(a), z + bord)))
    for a, b in zip(an, an[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    c = bm.verts.new((0, 0, .815))
    for i in range(n):
        bm.faces.new((an[-1][i], an[-1][(i + 1) % n], c))
    objet("chandelle", bm, [cire], base)
    bm = bmesh.new()  # mèche éteinte
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.004, radius2=.003, depth=.045, matrix=Matrix.Translation((.003, 0, .835)) @ Matrix.Rotation(.25, 4, "Y"))
    objet("meche", bm, [matiere("suie", None, teinte=(.01, .009, .008), rug=.95)], base)


def table():
    bm = bmesh.new()
    z = -EP_PLAT - .012
    v = [bm.verts.new((x, y, z)) for x, y in ((-5, -3.2), (6, -3.2), (6, 3.6), (-5, 3.6))]
    f = bm.faces.new(v)
    uv = bm.loops.layers.uv.verify()
    for lo in f.loops:
        lo[uv].uv = (lo.vert.co.x / 3.4, lo.vert.co.y / 3.4)
    objet("table", bm, [matiere("table", "table", force=1.0)], lisse=False)
    return z


def decor():
    z = table()
    livre_clos("pile_a", .95, 1.35, .17, (.62, .34, .26), (1.75, 1.02, z), (0, 0, -1.32))
    livre_clos("pile_b", .80, 1.15, .13, (.42, .46, .40), (1.80, .92, z + .171), (0, 0, -1.55), 5)
    bougeoir((-.72, 1.18, z))
    loupe((1.52, -.52, z + .020), (0, 0, -.55))


# ---------------------------------------------------------------- rendus

def cycles(l, h, ech):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "NONE"):
        try:
            p.compute_device_type = t
            break
        except TypeError:
            continue
    p.get_devices()
    for d in p.devices:
        d.use = d.type == p.compute_device_type
    sc.cycles.device = "GPU" if p.compute_device_type != "NONE" else "CPU"
    sc.cycles.samples, sc.cycles.use_denoising = ech, True
    sc.render.resolution_x, sc.render.resolution_y = l, h
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("nuit")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.012, .012, .014, 1)
    return sc


def lampe(genre, pos, cible, w, coul, taille, angle=None):
    d = bpy.data.lights.new("lampe", genre)
    d.energy, d.color = w, coul
    if genre == "AREA":
        d.size = taille
    else:
        d.shadow_soft_size = taille
    if angle:
        d.spot_size, d.spot_blend = angle, .9
    o = bpy.data.objects.new("lampe", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(cible) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def camera(pos, cible, focale, fstop=None, nette=None):
    c = bpy.data.cameras.new("cam")
    c.lens = focale
    o = bpy.data.objects.new("cam", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(cible) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        c.dof.focus_distance = (Vector(nette or cible) - Vector(pos)).length
    bpy.context.scene.camera = o


def fond():
    """Rayonnages hors de la zone de netteté, vus depuis la table."""
    vider()
    sc = cycles(2400, 1200, 160)
    bois = matiere("table", "table", force=1.0, teinte=(.8, .7, .62))
    teintes = [(.55, .30, .20), (.42, .34, .24), (.30, .34, .27), (.50, .17, .15), (.70, .58, .42), (.26, .22, .20), (.62, .44, .28)]
    bm = bmesh.new()
    larg, trave = 1.9, 5
    for t in range(-trave, trave + 1):
        boite(bm, (t * larg - larg / 2, 0, 2.2), (.09, .62, 5.4), .01)
    for r in range(8):
        boite(bm, (0, 0, -.45 + r * .72), (larg * (2 * trave + 1), .60, .055), .008)
    boite(bm, (0, .34, 2.2), (larg * (2 * trave + 1), .04, 5.6))
    uv_boite(bm, .5)
    objet("rayons", bm, [bois], lisse=False)
    gab = [livre_clos(f"g{k}", .40, random.uniform(.44, .60), random.uniform(.05, .13), teintes[k % 7], (0, 0, -50), (0, 0, 0), random.choice((3, 4, 5))) for k in range(22)]
    for r in range(7):
        for t in range(-trave, trave):
            x = t * larg - larg / 2 + .06
            while x < t * larg + larg / 2 - .20:
                if random.random() < .06:
                    x += random.uniform(.08, .34)
                    continue
                g = random.choice(gab)
                o = g.copy()
                sc.collection.objects.link(o)
                h, e = g.dimensions.y, g.dimensions.z
                o.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler()
                o.location = (x, -.27 + random.uniform(0, .05), -.42 + r * .72 + h / 2)
                if random.random() < .07:
                    o.rotation_euler.rotate_axis("X", .12)
                x += e + .003
    for g in gab:
        g.hide_render = True
    lampe("POINT", (-2.9, -1.7, 1.55), (0, 0, 0), 62, (1, .60, .27), .10)
    lampe("POINT", (3.6, -1.5, 2.1), (0, 0, 0), 24, (1, .55, .24), .10)
    lampe("AREA", (0, -4, 5), (0, 0, 1.2), 16, (.55, .66, 1), 3)
    camera((0, -6.2, 1.1), (0, 0, 1.45), 27, .22, (0, -2.4, 1.2))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(T_ / "fond.png")
    bpy.ops.render.render(write_still=True)


def portrait():
    vider()
    sc = cycles(1920, 1200, 256)
    livre()
    corps_ferme()
    decor()
    lampe("SPOT", (-2.1, 1.9, 3.1), (.45, -.05, 0), 900, (1, .70, .40), .16, .72)
    lampe("AREA", (3.4, 2.6, 1.6), (.5, 0, .1), 30, (.60, .72, 1), 1.2)
    lampe("AREA", (.4, -3.4, 1.4), (.5, 0, .1), 26, (1, .78, .52), 1.6)
    camera((1.55, -3.35, 2.25), (.56, .02, .10), 52, 5.6)
    sc.render.filepath = str(T_ / "portrait.png")
    bpy.ops.render.render(write_still=True)


def glb():
    vider()
    livre()
    decor()
    tri = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
    bpy.ops.export_scene.gltf(filepath=str(T_ / "grimoire.glb"), export_format="GLB", export_apply=True, export_yup=True,
                              export_tangents=False, export_image_format="AUTO", export_cameras=False, export_lights=False)
    print("triangles", tri)


if __name__ == "__main__":
    {"glb": glb, "fond": fond, "portrait": portrait}[sys.argv[-1]]()
