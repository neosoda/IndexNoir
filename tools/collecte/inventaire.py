"""Écrit docs/recherche/inventaire/README.md à partir des fichiers d'inventaire.

Statuts : identifiée (piste.json) ; téléchargée ou partielle (fichiers avec empreinte) ;
traitée (texte extrait) ; intégrée (une fiche ou une page du site l'emploie) ; inaccessible.
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[2]
I = R / "docs/recherche/inventaire"
DOCS = {p.stem for p in (R / "src/content/documents").glob("*.md")}
TRAITE = json.loads((I / "traitement.json").read_text("utf-8"))
PISTES = json.loads((I / "pistes.json").read_text("utf-8"))
# lot d'acquisition -> fiche ou page du site
INTEGRE = {
    "clm849": "documents/manuel-necromancie-munich", "ashley-ms5017": "documents/ashley-book-magical-charms", "survey-scottish-witchcraft": "ecosse",
    "gazu-hyakki-1": "documents/gazu-hyakki-yagyo", "gyosai-hyakki-gadan": "documents/gyosai-hyakki-gadan",
    "salem-records-woodward-2": "documents/records-salem", "potts-1845": "documents/potts-lancashire", "mather-1693": "documents/mather-wonders",
    "hopkins-1647": "documents/hopkins-discovery-witches", "newes-from-scotland": "documents/newes-from-scotland",
    "spee-cautio-1631": "documents/spee-cautio", "glanvill-saducismus": "documents/glanvill-saducismus",
    "hutchinson-essay-1718": "documents/hutchinson-essay", "met-falnama-muhammad": "documents/falnama-muhammad",
    "met-falnama-ali": "documents/falnama-ali", "met-coran-poche": "documents/coran-portatif-1785", "met-nesiamun": "documents/nesiamun-livre-morts",
    "met-opon-ifa": "documents/opon-ifa", "met-pustaha": "documents/pustaha-toba-batak",
}

lignes, total_f, total_o, n = [], 0, 0, {"téléchargé": 0, "partiel": 0, "inaccessible": 0}
for f in sorted(I.glob("*.json")):
    if f.name in ("traitement.json", "pistes.json"):
        continue
    x = json.loads(f.read_text("utf-8"))
    ident, octets = f.stem, sum(v["octets"] for v in x["fichiers"].values())
    total_f += len(x["fichiers"]); total_o += octets; n[x["statut"]] += 1
    page = INTEGRE.get(ident) or (f"documents/{ident[6:]}" if ident.startswith("fonds-") and ident[6:] in DOCS else "")
    lignes.append(f"| `{ident}` | {x['piste']} | {x['statut']} | {len(x['fichiers'])} | {octets / 1e6:.1f} | "
                  f"{'oui' if ident in TRAITE else 'non'} | {page or 'non'} |")

sortie = ["# Inventaire documentaire", "", "Généré par `python tools/collecte/inventaire.py`. Ne pas modifier à la main.", "",
          f"- Lots : {sum(n.values())} (téléchargés {n['téléchargé']}, partiels {n['partiel']}, inaccessibles {n['inaccessible']})",
          f"- Fichiers avec empreinte SHA-256 : {total_f}", f"- Volume : {total_o / 1e9:.2f} Go",
          f"- Lots avec texte extrait (automatique, non relu) : {len(TRAITE)}", "",
          "Les fichiers eux-mêmes sont dans `corpus/`, ignoré par Git. `python tools/collecte/acquerir.py` puis "
          "`python tools/collecte/acquerir.py --fonds` les reconstituent ; `--verifier` contrôle les empreintes.", "",
          "## Lots acquis", "", "| Lot | Piste | Statut | Fichiers | Mo | Texte | Intégré |", "| --- | --- | --- | ---: | ---: | --- | --- |", *lignes, "",
          "Un lot « partiel » du fonds du site est le plus souvent un manuscrit ou un volume sans OCR chez la Wellcome : le PDF est là, le texte n'existe pas.", "",
          "## Pistes restantes ou bloquées", "", "| Piste | État | Ce qui bloque ou reste à faire |", "| --- | --- | --- |",
          *[f"| [{p['piste']}]({p['url']}) | {p['etat']} | {p['note']} |" if p.get("url") else f"| {p['piste']} | {p['etat']} | {p['note']} |" for p in PISTES]]
(I / "README.md").write_text("\n".join(sortie) + "\n", "utf-8")
print("\n".join(sortie[4:8]))
