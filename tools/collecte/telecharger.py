"""Constitue une copie locale des originaux, hors du dépôt Git.

Lit src/data/provenance.json et range dans corpus/<id>/ le PDF fourni par
l'établissement, ou l'image en pleine taille pour les pièces d'une seule vue.
Chaque fichier est inscrit dans corpus/manifeste.json avec son adresse, sa
taille, son empreinte SHA-256, sa licence déclarée et la date.

Ne télécharge que les fonds ouverts : la Wellcome Collection et l'Internet
Archive. Les images sous licence non commerciale et les autres serveurs
(Vaticane, ProQuest) sont laissés à leur établissement.

Usage : python tools/collecte/telecharger.py [--max-mo 500] [id ...]
Sans identifiant : toutes les fiches. Relancer ne retélécharge rien.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import urllib.request

RACINE = pathlib.Path(__file__).resolve().parents[2]
CORPUS = RACINE / "corpus"
UA = {"User-Agent": "IndexCollector/1.0"}
HOTES = ("https://archive.org/", "https://iiif.archive.org/", "https://iiif.wellcomecollection.org/")


def ouvrir(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180)


def adresse(ident, fiche):
    """Renvoie (url, nom de fichier) ou (None, motif du refus)."""
    licence = fiche.get("licence", "").lower()
    if "-nc" in licence or "inlibrary" in licence:
        return None, "licence restrictive"
    url = fiche.get("pdf")
    nom = f"{ident}.pdf"
    manifeste = fiche.get("manifeste", "")
    if not url and fiche.get("vues") == 1 and manifeste.endswith("/info.json"):
        url = manifeste[: -len("info.json")] + "full/full/0/default.jpg"
        nom = f"{ident}.jpg"
    if not url:
        return None, "aucun fichier original proposé"
    if not url.startswith(HOTES):
        return None, "serveur hors de la liste des fonds ouverts"
    return url, nom


def telecharger(url, cible, maxi):
    partiel = cible.with_suffix(cible.suffix + ".partiel")
    empreinte, taille = hashlib.sha256(), 0
    try:
        with ouvrir(url) as r, partiel.open("wb") as f:
            annonce = int(r.headers.get("Content-Length") or 0)
            if annonce > maxi:
                raise ValueError(f"trop lourd ({annonce // 2**20} Mo)")
            while bloc := r.read(1 << 20):
                taille += len(bloc)
                if taille > maxi:
                    raise ValueError("trop lourd")
                empreinte.update(bloc)
                f.write(bloc)
            if annonce and taille != annonce:
                raise ValueError("transfert incomplet")
        partiel.replace(cible)
    finally:
        partiel.unlink(missing_ok=True)
    return taille, empreinte.hexdigest()


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("ids", nargs="*")
    a.add_argument("--max-mo", type=int, default=500)
    args = a.parse_args()
    provenance = json.loads((RACINE / "src/data/provenance.json").read_text("utf-8"))
    CORPUS.mkdir(exist_ok=True)
    journal = CORPUS / "manifeste.json"
    registre = json.loads(journal.read_text("utf-8")) if journal.exists() else {}
    echecs = []
    for ident in args.ids or sorted(provenance):
        fiche = provenance.get(ident)
        if fiche is None:
            echecs.append((ident, "identifiant inconnu"))
            continue
        url, nom = adresse(ident, fiche)
        if url is None:
            echecs.append((ident, nom))
            continue
        cible = CORPUS / ident / nom
        if cible.exists() and ident in registre:
            continue
        cible.parent.mkdir(exist_ok=True)
        try:
            taille, sha = telecharger(url, cible, args.max_mo * 2**20)
        except Exception as e:  # un échec ne doit pas arrêter la moisson
            echecs.append((ident, str(e)))
            continue
        registre[ident] = {
            "fichier": str(cible.relative_to(CORPUS)),
            "url": url,
            "page": fiche.get("page", ""),
            "licence": fiche.get("licence", "") or "non déclarée",
            "octets": taille,
            "sha256": sha,
            "telecharge_le": datetime.date.today().isoformat(),
        }
        journal.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", "utf-8")
        print(f"{ident} : {taille / 2**20:.1f} Mo", flush=True)
    total = sum(e["octets"] for e in registre.values())
    print(f"{len(registre)} originaux, {total / 2**20:.0f} Mo dans corpus/")
    for ident, motif in echecs:
        print(f"non pris : {ident} ({motif})")


if __name__ == "__main__":
    main()
