# Pipeline documentaire TikTok

Collecte l'audio des comptes suivis, le transcrit et en relève les noms et les
pistes à vérifier. Tout tourne en local, sans API payante.

```powershell
.\tools\tiktok\pipeline.ps1
```

| Option | Effet |
|---|---|
| `--limite 3` | ne traite que les 3 premières publications connues, sans collecte |
| `--sans-collecte` | ne télécharge rien |
| `--sans-analyse` | transcrit seulement (LM Studio inutile) |
| `--compte NOM` | limite à un compte (répétable) |
| `--reanalyser` | refait toutes les analyses, après un changement de consigne ou de modèle |

La commande se relance sans risque : seul ce qui manque est fait. `Ctrl+C`
interrompt, la relance reprend. Une publication en échec est retentée trois fois
par lancement. Un seul pipeline peut tourner à la fois.

Si un `yt-dlp` collecte déjà un compte, le pipeline n'en lance pas un second : il
traite les MP3 terminés (ceux inscrits dans `archive.txt`) et repasse toutes les
30 secondes jusqu'à la fin de la collecte.

## Prérequis

Python 3.12 dans `.venv` (`pip install -r tools/tiktok/requirements.txt`),
`yt-dlp` et `ffmpeg` dans le PATH, une carte NVIDIA, LM Studio avec le modèle de
`comptes.json`. Le pipeline ajoute lui-même les DLL NVIDIA du venv au PATH,
démarre le serveur LM Studio et charge le modèle.

## Réglages (`tools/tiktok/`)

- `comptes.json` : comptes suivis (sans `@`), Whisper, LM Studio.
- `alias.json` : orthographes à corriger, `{"nom entendu": "Nom usuel"}`.
- `verifications.json` : décisions humaines (voir plus bas).

Les alias ne touchent que les noms relevés, jamais la transcription. Après une
modification, relancer avec `--reanalyser`.

## Sorties (`data/tiktok/`, hors Git)

```
<compte>/<id>.mp3, <id>.info.json, archive.txt
<compte>/transcriptions/<id>.txt, .srt, .json
<compte>/analyses/<id>.json
synthese/a-verifier.md, index.json   noms et pistes, avec liens et horodatages
index.sqlite                         tables publications (état) et elements
journaux/pipeline.log, yt-dlp-<compte>.log
```

## Ce que vaut une information

Une vidéo n'est jamais une preuve. Le modèle ne peut donner que quatre statuts :
`temoignage`, `croyance`, `legende`, `affirmation_non_verifiee`. Le cinquième,
`fait_documente`, vient uniquement de `verifications.json`, et seulement avec une
source :

```json
{
  "Nick Pope": { "statut": "fait_documente", "source": "référence précise consultée" }
}
```

La clé est le nom normalisé (ou l'énoncé exact pour une affirmation). La décision
porte sur la synthèse.

Chaque élément garde sa provenance : publication, URL, segments, horodatages et
citation reprise de la transcription. `provenance_verifiee: false` signale un nom
absent des segments cités. La reconnaissance vocale et le modèle se trompent :
réécouter le passage avant tout usage.

## Droits

Les audios et les transcriptions appartiennent à leurs auteurs. Ils restent en
local (`data/` est ignoré par Git et par Docker) et ne sont pas republiés sans
autorisation. Rien de ce pipeline n'alimente le site.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tools/tiktok
```
