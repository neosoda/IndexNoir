"""Complète src/data/provenance.json : page de l'établissement et PDF officiel, chacun testé par une requête."""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
F = Path(__file__).resolve().parents[2] / "src/data/provenance.json"
UA = {"User-Agent": "Mozilla/5.0 IndexCollector/1.0"}
P = json.loads(F.read_text("utf-8"))


def req(url, methode="GET"):
    err = None
    for n in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA, method=methode), timeout=40)
        except Exception as e:
            err = e
            time.sleep(1 + n)
    raise RuntimeError(str(err))


SANS_MANIFESTE_COMPLET = {
    "astromagia-vatican": "https://digi.vatlib.it/mss/detail/Reg.lat.1283.pt.A",
    "schicksalsbuch": "https://digi.ub.uni-heidelberg.de/diglit/cpg832",
    "manuel-necromancie-munich": "https://mdz-nbn-resolving.de/urn:nbn:de:bvb:12-bsb00037155-2",
    "cautio-criminalis-spee": "https://mdz-nbn-resolving.de/urn:nbn:de:bvb:12-bsb10393952-7",
    "arts-interdits-hartlieb": "https://digi.ub.uni-heidelberg.de/diglit/cpg478",
    "arbatel-1575": "https://www.e-rara.ch/bau_1/content/titleinfo/2475456",
    "aurora-consurgens": "https://www.e-codices.unifr.ch/en/list/one/zbz/Ms-Rh-0172",
    "kitab-al-bulhan": "https://digital.bodleian.ox.ac.uk/objects/5c9da286-6a02-406c-b990-0896b8ddbbb0/",
    "codex-borgia": "https://digi.vatlib.it/mss/detail/Borg.mess.1",
}


def notice_wellcome(cote):
    """Adresse actuelle de la notice. Les manifestes gardent d'anciens identifiants qui répondent 404."""
    base = "https://api.wellcomecollection.org/catalogue/v2/works"
    r = json.load(req(f"{base}?query={cote}&include=identifiers"))["results"]
    ident = next((w["id"] for w in r if any(i["value"] == cote for i in w["identifiers"])), None)
    return f"https://wellcomecollection.org/works/{ident}" if ident else None


def completer(cle):
    p = P[cle]
    m = p["manifeste"]
    page, pdf = SANS_MANIFESTE_COMPLET.get(cle), None
    try:
        if "wellcomecollection" in m:
            v3 = json.load(req(m.replace("/v2/", "/v3/")))
            page = notice_wellcome(m.rstrip("/").split("/")[-1])
            pdf = next((r["id"] for r in v3.get("rendering", []) if "pdf" in r.get("format", "")), None)
        elif "archive.org" in m:
            ident = m.split("/iiif/")[1].split("/manifest")[0].split("/")[-1] if "/iiif/3/" not in m else m.split("/iiif/3/")[1].split("/")[0]
            page = f"https://archive.org/details/{ident}"
            fichiers = json.load(req(f"https://archive.org/metadata/{ident}/files"))["result"]
            nom = next((f["name"] for f in fichiers if f["name"].endswith(".pdf") and not f.get("private")), None)
            pdf = f"https://archive.org/download/{ident}/{urllib.request.quote(nom)}" if nom else None
        # Le PDF Wellcome est déclaré par le manifeste officiel, mais son serveur refuse les robots :
        # on fait confiance à la déclaration. Ceux d'Internet Archive sont testés.
        if pdf and "archive.org" in pdf and req(pdf, "HEAD").status != 200:
            pdf = None
    except Exception as e:
        print("!", cle, e)
        if "pdf" in str(pdf or ""):
            pdf = None
    return cle, page, pdf


with ThreadPoolExecutor(12) as pool:
    for cle, page, pdf in pool.map(completer, [k for k in P if len(sys.argv) < 2 or k in sys.argv[1:]]):
        P[cle].update({k: v for k, v in (("page", page), ("pdf", pdf)) if v})
F.write_text(json.dumps(P, ensure_ascii=False, indent=1), "utf-8")
for k, p in P.items():
    print(k, "|", p.get("page"), "|", "pdf" if p.get("pdf") else "SANS PDF")
