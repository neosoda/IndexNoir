"""Prévol LOCAL-FIRST, sans installation ni chargement de modèle."""
import argparse
import importlib.metadata
import json
import shutil
import subprocess
import sys


def commande(args, timeout=15):
    if not shutil.which(args[0]):
        return {"etat": "absent"}
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, errors="replace")
        return {"etat": "ok" if r.returncode == 0 else "erreur", "code": r.returncode,
                "sortie": r.stdout.strip(), "erreur": r.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"etat": "erreur", "erreur": str(e)}


def versions():
    resultat = {}
    for nom in ("PyMuPDF", "faster-whisper", "ctranslate2", "torch", "paddleocr", "paddlepaddle-gpu"):
        try:
            resultat[nom] = importlib.metadata.version(nom)
        except importlib.metadata.PackageNotFoundError:
            resultat[nom] = None
    return resultat


def diagnostic(probe_cuda=False):
    resultat = {"python": sys.version.split()[0], "interpreteur": sys.executable,
                "paquets": versions(),
                "gpu": commande(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free,power.draw,power.limit", "--format=csv,noheader,nounits"]),
                "ffmpeg": commande(["ffmpeg", "-version"]),
                "ollama_present": bool(shutil.which("ollama")),
                "sondes_cuda": {}}
    if probe_cuda:
        sondes = {
            "ctranslate2": "import ctranslate2 as c; print(c.get_cuda_device_count()); print(c.get_supported_compute_types('cuda'))",
            "torch": "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_capability(0) if torch.cuda.is_available() else None)",
        }
        for nom, code in sondes.items():
            if resultat["paquets"].get(nom):
                resultat["sondes_cuda"][nom] = commande([sys.executable, "-c", code], timeout=60)
    return resultat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-cuda", action="store_true", help="Interroger les runtimes CUDA installés, sans charger de modèle")
    args = parser.parse_args()
    print(json.dumps(diagnostic(args.probe_cuda), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
