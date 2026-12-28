"""Extrait le texte des originaux, relève les noms connus du site et met à jour l'index de traitement.

Entrée : corpus/originaux/  (après acquerir.py)
Sorties : corpus/texte/<id>.txt          texte brut, AUTOMATIQUE ET NON RELU
          corpus/entites/<id>.json       noms du site repérés, avec leurs pages
          docs/recherche/inventaire/traitement.json   résumé versionné

Source du texte, dans l'ordre : transcription participative, OCR fourni par l'établissement,
couche texte du PDF. Avec --ocr, les PDF sans texte passent par Tesseract (anglais, latin, français).
Usage : python tools/collecte/traiter.py [--ocr] [id ...]
"""
import html, json, re, shutil, subprocess, sys, unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CORPUS = RACINE / "corpus"
CONTENU = RACINE / "src/content"
INVENTAIRE = RACINE / "docs/recherche/inventaire"
MOTS = {
    "anglais": "the of and that was with which they his her not".split(),
    "latin": "et in est non ad quod qui cum sed ut vel".split(),
    "français": "les des que est dans pour qui une par il".split(),
    "allemand": "der die und das ist nicht ein den von zu".split(),
}


def noms_du_site():
    """Nom affiché et variantes des entités, personnes et lieux, avec la référence de leur fiche."""
    noms = {}
    for k, e in json.loads((CONTENU / "entites.json").read_text("utf-8")).items():
        for n in [e["nom"], *e.get("variantes", [])]:
            noms[n] = f"entites/{k}"
    for f in (CONTENU / "personnages").glob("*.md"):
        nom = re.search(r'^nom: "?(.+?)"?$', f.read_text("utf-8"), re.M).group(1)
        noms[nom] = f"personnages/{f.stem}"
    for k, x in json.loads((CONTENU / "lieux.json").read_text("utf-8")).items():
        noms[x["nom"]] = f"lieux/{k}"
    return {n: r for n, r in noms.items() if len(n) >= 4}


def plier(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def est_manuscrit(ident):
    fiche = CONTENU / "documents" / f"{ident.removeprefix('fonds-')}.md"
    return ident == "ashley-ms5017" or ident == "clm849" or (fiche.exists() and 'type: "manuscrit"' in fiche.read_text("utf-8").replace("type: manuscrit", 'type: "manuscrit"'))


def pages_du_texte(ident, ocr):
    """Rend (source du texte, liste de pages)."""
    d = CORPUS / "originaux" / ident
    if (d / "manifestes").is_dir():  # Newberry : transcriptions participatives, page par page
        pages = []
        for f in sorted((d / "manifestes").glob("*.json")):
            meta = json.loads(f.read_text("utf-8")).get("metadata", [])
            t = next((m["value"] for m in meta if m.get("label") == "Transcription"), "")
            pages.append(re.sub(r"<[^>]+>", " ", html.unescape(t if isinstance(t, str) else " ".join(t))))
        return "transcription participative", pages
    for f in [*d.glob("*_djvu.txt"), *d.glob("texte.txt")]:
        return "OCR de l’établissement", f.read_text("utf-8", errors="replace").split("\f")
    deja = CORPUS / "texte" / f"{ident}.txt"
    if ident.startswith("fonds-") and not ocr and deja.exists() and "\f" in (brut := deja.read_text("utf-8")):
        return "OCR Tesseract local", brut.split("\f")  # un OCR long n'est pas refait
    pdfs = sorted(d.glob("*.pdf"))
    if not pdfs:
        return None, []
    import pymupdf
    with pymupdf.open(pdfs[0]) as doc:
        pages = [p.get_text() for p in doc]
        if sum(map(len, pages)) > 200 * max(1, len(pages)) // 4:
            return "couche texte du PDF", pages
        if not (ocr and shutil.which("tesseract")) or est_manuscrit(ident):  # Tesseract ne lit pas l'écriture à la main
            return None, []
        pages = []
        for p in doc:
            image = p.get_pixmap(dpi=250).tobytes("png")
            r = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng+lat+fra"], input=image, capture_output=True)
            pages.append(r.stdout.decode("utf-8", "replace"))
        return "OCR Tesseract local", pages


def traiter(ident, noms, ocr):
    source, pages = pages_du_texte(ident, ocr)
    texte = "\f".join(pages)
    if not texte.strip():
        return ident, None
    (CORPUS / "texte").mkdir(parents=True, exist_ok=True)
    (CORPUS / "texte" / f"{ident}.txt").write_text(texte, "utf-8")
    plies = [plier(p) for p in pages]
    mots = Counter(re.findall(r"[a-z]+", " ".join(plies)))
    total = sum(mots.values()) or 1
    scores = {lg: sum(mots[plier(m)] for m in liste) / total for lg, liste in MOTS.items()}
    langue = max(scores, key=scores.get)
    mentions = {}
    motifs = {plier(n): (n, r) for n, r in noms.items()}
    regex = re.compile(r"\b(" + "|".join(sorted(map(re.escape, motifs), key=len, reverse=True)) + r")\b")
    for i, p in enumerate(plies, 1):
        for m in regex.findall(p):
            nom, ref = motifs[m]
            x = mentions.setdefault(ref, {"nom": nom, "occurrences": 0, "pages": []})
            x["occurrences"] += 1
            if i not in x["pages"]:
                x["pages"].append(i)
    (CORPUS / "entites").mkdir(parents=True, exist_ok=True)
    (CORPUS / "entites" / f"{ident}.json").write_text(json.dumps(mentions, ensure_ascii=False, indent=1), "utf-8")
    return ident, {"source_du_texte": source, "pages_de_texte": len(pages), "caracteres": len(texte),
                   "langue_estimee": langue if scores[langue] > 0.03 else "indéterminée",
                   "fiches_mentionnees": len(mentions),
                   "principales_mentions": [r for r, _ in sorted(mentions.items(), key=lambda t: -t[1]["occurrences"])[:8]],
                   "relu": False}


def main():
    ocr = "--ocr" in sys.argv
    choix = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(p.name for p in (CORPUS / "originaux").iterdir())
    sortie = INVENTAIRE / "traitement.json"
    bilan = json.loads(sortie.read_text("utf-8")) if sortie.exists() else {}
    noms = noms_du_site()
    with ProcessPoolExecutor() as pool:
        for ident, r in pool.map(traiter, choix, [noms] * len(choix), [ocr] * len(choix)):
            if r:
                bilan[ident] = r
            print(ident, "->", r["source_du_texte"] if r else "pas de texte exploitable", flush=True)
    sortie.write_text(json.dumps(dict(sorted(bilan.items())), ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(len(bilan), "documents avec texte,", sum(x["caracteres"] for x in bilan.values()), "caractères")


if __name__ == "__main__":
    main()
