"""Pipeline documentaire TikTok de L'Index Noir : collecte, transcription, analyse.

Tout reste local, sous data/tiktok/ (hors Git). Voir docs/tiktok.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import msvcrt
import os
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import analyse

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent.parent
DONNEES = RACINE / "data" / "tiktok"
ESSAIS_MAX = 3
log = logging.getLogger("tiktok")


# --- fichiers ------------------------------------------------------------

def ecrire(chemin: Path, texte: str) -> None:
    """Écriture atomique : une interruption ne laisse jamais de fichier tronqué."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_name(chemin.name + ".tmp")
    provisoire.write_text(texte, encoding="utf-8")
    os.replace(provisoire, chemin)


def termines(dossier: Path) -> list[Path]:
    """MP3 dont le téléchargement est fini.

    yt-dlp n'inscrit un identifiant dans archive.txt qu'après la conversion
    complète : c'est la seule preuve que le MP3 n'est plus en cours d'écriture.
    """
    archive = dossier / "archive.txt"
    if not archive.exists():
        return []
    ids = {ligne.split()[-1] for ligne in archive.read_text(encoding="utf-8").splitlines() if ligne.strip()}
    prets = (dossier / f"{i}.mp3" for i in ids)
    return sorted(p for p in prets if p.exists() and p.with_suffix(".info.json").exists())


# --- index SQLite ---------------------------------------------------------

def ouvrir(chemin: Path) -> sqlite3.Connection:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(chemin, timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS publications(
            compte TEXT, id TEXT, url TEXT, titre TEXT, publie_le TEXT, duree REAL,
            audio TEXT, sha256 TEXT, doublon_de TEXT,
            transcription TEXT NOT NULL DEFAULT 'a_faire',
            analyse TEXT NOT NULL DEFAULT 'a_faire',
            essais INTEGER NOT NULL DEFAULT 0, erreur TEXT, maj TEXT,
            PRIMARY KEY(compte, id));
        CREATE TABLE IF NOT EXISTS elements(
            compte TEXT, id TEXT, categorie TEXT, nom_audio TEXT, nom_normalise TEXT,
            enonce TEXT, statut TEXT, source TEXT, citation TEXT,
            debut REAL, fin REAL, url TEXT, modele TEXT);
        CREATE INDEX IF NOT EXISTS elements_publication ON elements(compte, id);
    """)
    return db


def maintenant() -> str:
    return datetime.now().isoformat(timespec="seconds")


def marquer(db: sqlite3.Connection, compte: str, ident: str, **champs) -> None:
    champs["maj"] = maintenant()
    colonnes = ", ".join(f"{c} = ?" for c in champs)
    with db:
        db.execute(f"UPDATE publications SET {colonnes} WHERE compte = ? AND id = ?",
                   (*champs.values(), compte, ident))


def inscrire(db: sqlite3.Connection, compte: str, dossier: Path) -> int:
    """Ajoute les publications terminées encore inconnues ; renvoie leur nombre."""
    connus = {r["id"] for r in db.execute("SELECT id FROM publications WHERE compte = ?", (compte,))}
    nouveaux = 0
    for mp3 in termines(dossier):
        ident = mp3.stem
        if ident in connus:
            continue
        try:
            meta = json.loads(mp3.with_suffix(".info.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            log.warning("%s : métadonnées illisibles (%s), nouvel essai au prochain passage", ident, e)
            continue
        empreinte = hashlib.sha256(mp3.read_bytes()).hexdigest()
        jumeau = db.execute("SELECT id FROM publications WHERE sha256 = ? AND doublon_de IS NULL",
                            (empreinte,)).fetchone()
        etat = "doublon" if jumeau else "a_faire"
        with db:
            db.execute(
                "INSERT INTO publications(compte, id, url, titre, publie_le, duree, audio, sha256,"
                " doublon_de, transcription, analyse, maj) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (compte, ident, meta.get("webpage_url"), meta.get("title"), meta.get("upload_date"),
                 meta.get("duration"), str(mp3), empreinte, jumeau["id"] if jumeau else None,
                 etat, etat, maintenant()))
        nouveaux += 1
    return nouveaux


# --- collecte -------------------------------------------------------------

def collecte_externe(dossier: Path) -> bool:
    """Vrai si un yt-dlp tourne déjà sur ce dossier (lancé par nous ou ailleurs)."""
    sortie = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process -Filter \"Name='yt-dlp.exe'\" | ForEach-Object CommandLine"],
        capture_output=True, text=True, timeout=60, check=True).stdout
    return dossier.name.lower() in sortie.replace("\\", "/").lower()


def lancer_collecte(compte: str, dossier: Path) -> subprocess.Popen:
    journal = DONNEES / "journaux" / f"yt-dlp-{compte}.log"
    journal.parent.mkdir(parents=True, exist_ok=True)
    dossier.mkdir(parents=True, exist_ok=True)
    with journal.open("a", encoding="utf-8") as sortie:
        return subprocess.Popen(
            ["yt-dlp", "-x", "--audio-format", "mp3", "--ignore-errors",
             "--sleep-requests", "2", "--sleep-interval", "5", "--write-info-json",
             "--download-archive", str(dossier / "archive.txt"),
             "-o", str(dossier / "%(id)s.%(ext)s"),
             f"https://www.tiktok.com/@{compte}"],
            stdout=sortie, stderr=subprocess.STDOUT)


# --- transcription --------------------------------------------------------

def preparer_cuda() -> None:
    """Rend visibles les DLL NVIDIA installées dans le venv (avant d'importer ctranslate2)."""
    dossiers = [str(p) for p in Path(sys.prefix, "Lib", "site-packages", "nvidia").glob("*/bin")]
    if not dossiers:
        raise RuntimeError("DLL NVIDIA absentes du venv : pip install -r tools/tiktok/requirements.txt")
    for d in dossiers:
        os.add_dll_directory(d)
    os.environ["PATH"] = os.pathsep.join(dossiers + [os.environ["PATH"]])


class Transcripteur:
    """Modèle Whisper chargé une seule fois, à la première publication à traiter."""

    def __init__(self, reglages: dict):
        self.reglages = reglages
        self._lot = None

    def __call__(self, audio: str) -> dict:
        if self._lot is None:
            preparer_cuda()
            from faster_whisper import BatchedInferencePipeline, WhisperModel
            log.info("Chargement de Whisper %s (CUDA, %s)", self.reglages["modele"], self.reglages["calcul"])
            options = {"device": "cuda", "compute_type": self.reglages["calcul"]}
            try:  # cache local d'abord : aucun appel réseau une fois le modèle téléchargé
                modele = WhisperModel(self.reglages["modele"], local_files_only=True, **options)
            except Exception:
                log.info("Modèle absent du cache, téléchargement")
                modele = WhisperModel(self.reglages["modele"], **options)
            self._lot = BatchedInferencePipeline(modele)
        segments, info = self._lot.transcribe(
            audio, language=self.reglages.get("langue"), batch_size=self.reglages["lot"],
            without_timestamps=False)
        liste = [{"n": n, "debut": round(s.start, 2), "fin": round(s.end, 2), "texte": s.text.strip()}
                 for n, s in enumerate(segments)]
        return {"langue": info.language, "duree": info.duration, "modele": self.reglages["modele"],
                "segments": liste}


def horodatage(secondes: float) -> str:
    ms = round(secondes * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def srt(segments: list[dict]) -> str:
    return "".join(f"{i}\n{horodatage(s['debut'])} --> {horodatage(s['fin'])}\n{s['texte']}\n\n"
                   for i, s in enumerate(segments, 1))


def exporter(base: Path, resultat: dict) -> None:
    ecrire(base.with_suffix(".txt"), "\n".join(s["texte"] for s in resultat["segments"]) + "\n")
    ecrire(base.with_suffix(".srt"), srt(resultat["segments"]))
    ecrire(base.with_suffix(".json"), json.dumps(resultat, ensure_ascii=False, indent=2))


# --- traitement -----------------------------------------------------------

def a_traiter(db: sqlite3.Connection, etape: str, limite: set | None) -> list[sqlite3.Row]:
    condition = "analyse IN ('a_faire','erreur') AND transcription = 'fait'" if etape == "analyse" \
        else "transcription IN ('a_faire','erreur')"
    lignes = db.execute(f"SELECT * FROM publications WHERE {condition} AND essais < ? ORDER BY publie_le, id",
                        (ESSAIS_MAX,)).fetchall()
    return [r for r in lignes if limite is None or (r["compte"], r["id"]) in limite]


def echec(db: sqlite3.Connection, pub: sqlite3.Row, etape: str, erreur: Exception) -> None:
    log.error("%s %s : %s", etape, pub["id"], erreur)
    marquer(db, pub["compte"], pub["id"], essais=pub["essais"] + 1,
            erreur=f"{etape}: {erreur}"[:500], **{etape: "erreur"})


def transcrire(db, transcripteur, limite) -> None:
    file = a_traiter(db, "transcription", limite)
    for i, pub in enumerate(file, 1):
        debut = time.monotonic()
        try:
            resultat = transcripteur(pub["audio"])
            resultat.update(id=pub["id"], compte=pub["compte"], url=pub["url"],
                            sha256_audio=pub["sha256"], transcrit_le=maintenant())
            exporter(DONNEES / pub["compte"] / "transcriptions" / pub["id"], resultat)
        except Exception as e:  # une publication illisible ne doit pas arrêter le lot
            echec(db, pub, "transcription", e)
            continue
        marquer(db, pub["compte"], pub["id"], transcription="fait", essais=0, erreur=None)
        log.info("Transcription %d/%d %s (%.0f s d'audio en %.1f s)",
                 i, len(file), pub["id"], resultat["duree"], time.monotonic() - debut)


def analyser(db, analyste, limite) -> None:
    file = a_traiter(db, "analyse", limite)
    if not file:
        return
    analyste.preparer()

    def une(pub: dict) -> dict:
        base = DONNEES / pub["compte"]
        trans = json.loads((base / "transcriptions" / f"{pub['id']}.json").read_text(encoding="utf-8"))
        resultat = analyste(pub, trans["segments"])
        ecrire(base / "analyses" / f"{pub['id']}.json", json.dumps(resultat, ensure_ascii=False, indent=2))
        return resultat

    # Seules les requêtes au modèle sont parallèles ; SQLite reste dans ce fil.
    pool = ThreadPoolExecutor(analyste.reglages.get("paralleles", 1))
    try:
        futurs = {pool.submit(une, dict(pub)): pub for pub in file}
        for i, futur in enumerate(as_completed(futurs), 1):
            pub = futurs[futur]
            try:
                resultat = futur.result()
                analyse.indexer(db, resultat)
            except analyse.LMStudioIndisponible:
                raise  # panne du serveur, pas de la publication : on reporte tout
            except Exception as e:
                echec(db, pub, "analyse", e)
                continue
            marquer(db, pub["compte"], pub["id"], analyse="fait", essais=0, erreur=None)
            log.info("Analyse %d/%d %s (%d éléments)", i, len(file), pub["id"], len(resultat["elements"]))
    finally:
        pool.shutdown(cancel_futures=True)


# --- programme ------------------------------------------------------------

def verrouiller():
    DONNEES.mkdir(parents=True, exist_ok=True)
    verrou = (DONNEES / ".verrou").open("w")
    try:
        msvcrt.locking(verrou.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        sys.exit("Un autre pipeline tourne déjà.")
    return verrou


def configurer_journal() -> None:
    (DONNEES / "journaux").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(),
                  logging.FileHandler(DONNEES / "journaux" / "pipeline.log", encoding="utf-8")])


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compte", action="append", help="limiter à ce compte (répétable)")
    p.add_argument("--limite", type=int, help="ne traiter que les N premières publications (validation)")
    p.add_argument("--sans-collecte", action="store_true", help="ne rien télécharger")
    p.add_argument("--sans-analyse", action="store_true", help="transcrire seulement")
    p.add_argument("--reanalyser", action="store_true", help="refaire toutes les analyses")
    p.add_argument("--attente", type=int, default=30, help="secondes entre deux passages pendant la collecte")
    return p.parse_args()


def main() -> int:
    args = arguments()
    config = json.loads((ICI / "comptes.json").read_text(encoding="utf-8"))
    verrou = verrouiller()
    configurer_journal()
    db = ouvrir(DONNEES / "index.sqlite")
    if args.reanalyser:
        with db:
            db.execute("UPDATE publications SET analyse = 'a_faire', essais = 0 WHERE analyse != 'doublon'")
    # Un nouveau lancement redonne leur chance aux échecs précédents.
    with db:
        db.execute("UPDATE publications SET essais = 0")

    comptes = args.compte or config["comptes"]
    dossiers = {c: DONNEES / c for c in comptes}
    a_collecter = [] if args.sans_collecte or args.limite else list(comptes)
    collecte: subprocess.Popen | None = None
    transcripteur = Transcripteur(config["whisper"])
    analyste = analyse.Analyste(config["lm_studio"])
    limite: set | None = None

    try:
        while True:
            if collecte and collecte.poll() is not None:
                log.info("Collecte terminée (code %d)", collecte.returncode)
                collecte = None
            while a_collecter and not collecte:
                compte = a_collecter.pop(0)
                if collecte_externe(dossiers[compte]):
                    log.info("@%s : une collecte tourne déjà, aucun second téléchargement", compte)
                else:
                    log.info("@%s : collecte incrémentale", compte)
                    collecte = lancer_collecte(compte, dossiers[compte])
            # Lu avant le balayage, pour ne pas manquer un fichier terminé entre les deux.
            en_cours = bool(collecte or a_collecter) or any(collecte_externe(d) for d in dossiers.values())

            for compte, dossier in dossiers.items():
                nouveaux = inscrire(db, compte, dossier)
                if nouveaux:
                    log.info("@%s : %d nouvelle(s) publication(s)", compte, nouveaux)
            if args.limite and limite is None:
                limite = {(r["compte"], r["id"]) for r in db.execute(
                    "SELECT compte, id FROM publications WHERE doublon_de IS NULL ORDER BY publie_le, id LIMIT ?",
                    (args.limite,))}

            transcrire(db, transcripteur, limite)
            if not args.sans_analyse:
                try:
                    analyser(db, analyste, limite)
                except analyse.LMStudioIndisponible as e:
                    log.error("Analyse reportée : %s", e)
            analyse.synthese(db, DONNEES)

            if args.limite or not en_cours:
                break
            log.info("Collecte en cours, prochain passage dans %d s", args.attente)
            time.sleep(args.attente)
    except KeyboardInterrupt:
        log.warning("Interrompu ; relancer la même commande reprend là où il s'est arrêté")
        return 130
    finally:
        if collecte and collecte.poll() is None:
            collecte.terminate()

    bilan = db.execute("SELECT COUNT(*) total, SUM(transcription='fait') t, SUM(analyse='fait') a,"
                       " SUM(doublon_de IS NOT NULL) d, SUM(transcription='erreur' OR analyse='erreur') e"
                       " FROM publications").fetchone()
    log.info("Bilan : %d publications, %d transcrites, %d analysées, %d doublons, %d en erreur",
             bilan["total"], bilan["t"] or 0, bilan["a"] or 0, bilan["d"] or 0, bilan["e"] or 0)
    verrou.close()
    return 1 if bilan["e"] else 0


if __name__ == "__main__":
    sys.exit(main())
