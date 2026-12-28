"""Télécharge, vérifie et inventorie les documents listés dans acquisitions.json.

Les originaux vont dans corpus/originaux/<id>/ (ignoré par Git) et ne sont jamais modifiés.
L'inventaire versionné, docs/recherche/inventaire/<id>.json, garde pour chaque fichier son URL,
sa taille et son empreinte SHA-256. Relancer le script ne retélécharge que ce qui manque ou diffère,
et signale tout fichier dont le contenu a changé chez l'institution.

Usage : python tools/collecte/acquerir.py [id ...]      (tout par défaut)
        python tools/collecte/acquerir.py --fonds     (documents déjà au catalogue du site : texte et PDF)
        python tools/collecte/acquerir.py --verifier    (recalcule les empreintes, sans réseau)

Seules les interfaces publiques prévues pour cela sont utilisées (IIIF, API, téléchargements
officiels). Une page qui refuse les robots est notée « inaccessible » et n'est pas contournée.
"""
import datetime, hashlib, json, sys, threading, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CORPUS = RACINE / "corpus"
INVENTAIRE = RACINE / "docs/recherche/inventaire"
CATALOGUE = json.loads((Path(__file__).parent / "acquisitions.json").read_text("utf-8"))
UA = {"User-Agent": "IndexNoir-collecte/1.0 (+https://github.com/neosoda/IndexNoir)"}
VERROU = threading.Lock()


def journal(message):
    with VERROU:
        CORPUS.mkdir(exist_ok=True)
        with (CORPUS / "journal.log").open("a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now(datetime.UTC).isoformat(timespec='seconds')} {message}\n")
    print(message, flush=True)


def ouvrir(url, essais=4):
    for n in range(essais):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):  # refus ou absence : insister ne sert à rien
                raise
            erreur = e
        except Exception as e:  # noqa: BLE001 - coupures passagères
            erreur = e
        time.sleep(2 ** n)
    raise erreur


def lire_json(url):
    with ouvrir(url) as r:
        return json.load(r)


def empreintes(chemin):
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with chemin.open("rb") as f:
        while bloc := f.read(1 << 20):
            sha.update(bloc)
            md5.update(bloc)
    return sha.hexdigest(), md5.hexdigest()


def controler(chemin):
    """Ouvre réellement le fichier selon son type. Lève une exception s'il est abîmé."""
    suf = chemin.suffix.lower()
    if suf in (".jpg", ".jpeg", ".png", ".jp2"):
        from PIL import Image
        with Image.open(chemin) as im:
            im.load() if suf != ".jp2" else im.verify()
    elif suf == ".pdf":
        import pymupdf
        with pymupdf.open(chemin) as d:
            if not d.page_count:
                raise ValueError("PDF sans page")
    elif suf == ".zip":
        with zipfile.ZipFile(chemin) as z:
            if z.testzip():
                raise ValueError("archive abîmée")
    elif suf == ".json":
        json.loads(chemin.read_bytes())
    elif chemin.stat().st_size == 0:
        raise ValueError("fichier vide")


# ---------- résolution : chaque type rend (métadonnées, [(nom, url, md5 attendu)]) ----------

def texte(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return " ; ".join(texte(x) for x in v)
    return v.get("@value", "") if isinstance(v, dict) else ""


def vues_iiif(m):
    for i, c in enumerate(m["sequences"][0]["canvases"], 1):
        yield i, c["images"][0]["resource"]["service"]["@id"].rstrip("/")


def iiif(s):
    m = lire_json(s["manifeste"])
    fichiers = [("manifest.json", s["manifeste"], None)]
    fichiers += [(f"vues/{i:04d}.jpg", f"{v}/full/full/0/default.jpg", None) for i, v in vues_iiif(m)]
    return {"titre": texte(m.get("label")), "licence_declaree": m.get("license", "")}, fichiers


def contentdm(s):
    """Pages d'un manuscrit publiées comme des manifestes IIIF aux identifiants consécutifs."""
    fichiers, n, rates = [], s["premier"], 0
    while rates < 3 and n < s["premier"] + 1000:
        url = f"{s['base']}/2/{s['collection']}:{n}/manifest.json"
        try:
            m = lire_json(url)
        except Exception:  # noqa: BLE001 - identifiant absent
            m = None
        if m and texte(m.get("label")).startswith(s["prefixe"]):
            nom = texte(m["label"])
            _, v = next(vues_iiif(m))
            fichiers += [(f"manifestes/{nom}.json", url, None), (f"vues/{nom}.jpg", f"{v}/full/full/0/default.jpg", None)]
            rates = 0
        else:
            rates += 1
        n += 1
    return {"titre": "Book of magical charms"}, fichiers


def ia(s):
    d = lire_json(f"https://archive.org/metadata/{s['ia']}")
    if "metadata" not in d:
        raise FileNotFoundError("aucun document sous cet identifiant")
    meta = d["metadata"]
    base = f"https://archive.org/download/{s['ia']}/"
    voulus = {"Text PDF", "DjVuTXT", "MARC", "Dublin Core", "EPUB"}
    if s.get("images"):
        voulus.add("Single Page Processed JP2 ZIP")
    publics = [f for f in d["files"] if not f.get("private")]
    if not any(f["format"] == "Text PDF" for f in publics):
        voulus |= {"Image Container PDF", "Additional Text PDF"}
    fichiers = [(f["name"], base + urllib.parse.quote(f["name"]), f.get("md5"))
                for f in publics if f["format"] in voulus]
    if not fichiers:
        raise PermissionError("aucun fichier public (prêt numérique ou accès restreint)")
    fichiers.append(("metadata.json", f"https://archive.org/metadata/{s['ia']}", None))
    return {"titre": meta.get("title"), "auteur": meta.get("creator"), "licence_declaree": meta.get("licenseurl") or meta.get("possible-copyright-status", ""),
            "notice": f"https://archive.org/details/{s['ia']}"}, fichiers


def met(s):
    url = f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{s['objet']}"
    o = lire_json(url)
    if o["accessionNumber"] != s["cote"]:
        raise ValueError(f"cote {o['accessionNumber']} au lieu de {s['cote']}")
    fichiers = [("objet.json", url, None)]
    if o["isPublicDomain"]:
        images = [o["primaryImage"], *o["additionalImages"]]
        fichiers += [(f"vues/{i:02d}.jpg", u.replace(" ", "%20"), None) for i, u in enumerate(filter(None, images), 1)]
    return {"titre": o["title"], "date": o["objectDate"], "institution": "Metropolitan Museum of Art, New York",
            "licence_declaree": "CC0 (Open Access)" if o["isPublicDomain"] else "droits réservés, images non collectées",
            "notice": o["objectURL"]}, fichiers


def dspace(s):
    d = lire_json(f"{s['base']}/core/items/{s['item']}/bundles?embed=bitstreams&size=50")
    fichiers = []
    for paquet in d["_embedded"]["bundles"]:
        if paquet["name"] in ("ORIGINAL", "LICENSE", "CC-LICENSE"):
            for b in paquet["_embedded"]["bitstreams"]["_embedded"]["bitstreams"]:
                md5 = b["checkSum"]["value"] if b["checkSum"]["checkSumAlgorithm"] == "MD5" else None
                fichiers.append((b["name"], b["_links"]["content"]["href"], md5))
    return {"titre": "Survey of Scottish Witchcraft"}, fichiers


def loc(s):
    d = lire_json(s["notice"] + "?fo=json")
    fichiers = [("notice.json", s["notice"] + "?fo=json", None)]
    fichiers += [(r["pdf"].rsplit("/", 1)[-1], r["pdf"], None) for r in d["resources"] if r.get("pdf")]
    return {"titre": d["item"]["title"]}, fichiers


def url(s):
    """Fichier unique en accès libre."""
    return {}, [(s["nom"], s["url"], None)]


def fonds(s):
    """Document déjà au catalogue du site : manifeste, texte OCR de l'établissement et PDF officiel."""
    m = s["manifeste"]
    fichiers = [("manifest.json", m, None)]
    if "wellcomecollection" in m:
        fichiers.append(("texte.txt", "https://iiif.wellcomecollection.org/text/v1/" + m.rstrip("/").split("/")[-1], None))
    elif "archive.org" in m:
        ident = m.split("/iiif/")[1].split("/")[0]
        for f in lire_json(f"https://archive.org/metadata/{ident}")["files"]:
            if f["format"] == "DjVuTXT" and not f.get("private"):
                fichiers.append((f["name"], f"https://archive.org/download/{ident}/{urllib.parse.quote(f['name'])}", f.get("md5")))
    if s.get("pdf"):
        fichiers.append(("document.pdf", s["pdf"], None))
    return {}, fichiers


def fonds_existant():
    """Ajoute au catalogue un lot « fonds-<id> » par document du site qui n'a pas déjà son lot."""
    provenance = json.loads((RACINE / "src/data/provenance.json").read_text("utf-8"))
    deja = {s.get("ia") for s in CATALOGUE.values()} | {"clm849", "ashley-book-magical-charms", "gyosai-hyakki-gadan"}
    for ident, p in provenance.items():
        if ident in deja or any(x and x in p["manifeste"] for x in deja):
            continue
        CATALOGUE[f"fonds-{ident}"] = {"type": "fonds", "piste": "Fonds du site", "manifeste": p["manifeste"], "pdf": p.get("pdf"),
                                       "notice": p.get("page"), "licence": p.get("licence") or "voir la fiche du document"}


RESOLVEURS = {"url": url, "fonds": fonds, "iiif": iiif, "contentdm": contentdm, "ia": ia, "met": met, "dspace": dspace, "loc": loc}


def telecharger(ident, nom, url, md5, connu):
    dest = CORPUS / "originaux" / ident / nom
    ancien = connu.get(nom)
    if dest.exists() and ancien and dest.stat().st_size == ancien["octets"]:
        return nom, ancien, None
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")
        with ouvrir(url) as r, part.open("wb") as f:
            attendu = r.headers.get("Content-Length")
            while bloc := r.read(1 << 20):
                f.write(bloc)
        if attendu and part.stat().st_size != int(attendu):
            raise ValueError("téléchargement tronqué")
        sha, calcule = empreintes(part)
        # Les réponses d'API (métadonnées) changent d'une fois à l'autre ; leur md5 n'est pas publié.
        if md5 and calcule != md5 and not nom.endswith(("_dc.xml", "_marc.xml")):
            raise ValueError("md5 différent de celui publié par l'institution")
        part.replace(dest)
        controler(dest)
        fiche = {"url": url, "octets": dest.stat().st_size, "sha256": sha, "collecte_le": datetime.date.today().isoformat()}
        if ancien and ancien["sha256"] != sha:
            fiche["remplace_sha256"] = ancien["sha256"]
        return nom, fiche, None
    except Exception as e:  # noqa: BLE001 - l'échec est journalisé, pas masqué
        return nom, None, f"{type(e).__name__}: {e}"


def acquerir(ident):
    s = CATALOGUE[ident]
    sortie = INVENTAIRE / f"{ident}.json"
    avant = json.loads(sortie.read_text("utf-8")) if sortie.exists() else {}
    connu = avant.get("fichiers", {})
    fiche = {k: v for k, v in s.items() if k not in ("base", "premier", "prefixe", "images", "facultatif")}
    try:
        meta, liste = RESOLVEURS[s["type"]](s)
    except Exception as e:  # noqa: BLE001
        journal(f"INACCESSIBLE {ident} : {type(e).__name__}: {e}")
        fiche.update(statut="inaccessible", probleme=f"{type(e).__name__}: {e}", fichiers=connu)
    else:
        fiche.update({k: v for k, v in meta.items() if v and k not in s})
        fiche["licence_declaree"] = meta.get("licence_declaree", "")
        fichiers, echecs = {}, {}
        with ThreadPoolExecutor(4) as pool:  # politesse envers les serveurs
            for nom, f, err in pool.map(lambda t: telecharger(ident, *t, connu), liste):
                if f:
                    fichiers[nom] = f
                else:
                    echecs[nom] = err
                    journal(f"ÉCHEC {ident}/{nom} : {err}")
        statut = "téléchargé" if not echecs else ("partiel" if fichiers else "inaccessible")
        fiche.update(statut=statut, echecs=echecs, fichiers=dict(sorted(fichiers.items())))
        journal(f"{statut.upper()} {ident} : {len(fichiers)}/{len(liste)} fichiers, {sum(f['octets'] for f in fichiers.values()) / 1e6:.1f} Mo")
    INVENTAIRE.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(fiche, ensure_ascii=False, indent=1) + "\n", "utf-8")


def verifier():
    total = abimes = absents = 0
    for f in sorted(INVENTAIRE.glob("*.json")):
        if f.name in ("pistes.json", "traitement.json"):
            continue
        for nom, x in json.loads(f.read_text("utf-8"))["fichiers"].items():
            p = CORPUS / "originaux" / f.stem / nom
            total += 1
            if not p.exists():
                absents += 1
            elif empreintes(p)[0] != x["sha256"]:
                abimes += 1
                print("EMPREINTE DIFFÉRENTE", p)
    print(f"{total} fichiers inventoriés, {absents} absents localement, {abimes} différents.")
    sys.exit(1 if abimes else 0)


if __name__ == "__main__":
    if "--verifier" in sys.argv:
        verifier()
    choix = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--fonds" in sys.argv:
        fonds_existant()
        choix = choix or [i for i in CATALOGUE if i.startswith("fonds-")]
    for i in choix or list(CATALOGUE):
        acquerir(i)
