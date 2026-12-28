# Pipeline documentaire TikTok de L'Index Noir. Voir docs/tiktok.md.
#   .\tools\tiktok\pipeline.ps1              tout : collecte, transcription, analyse
#   .\tools\tiktok\pipeline.ps1 --limite 3   validation sur trois publications
$python = Join-Path $PSScriptRoot '..\..\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { Write-Error "Venv absent : py -3.12 -m venv .venv puis pip install -r tools/tiktok/requirements.txt"; exit 1 }
foreach ($outil in 'yt-dlp', 'ffmpeg') {
    if (-not (Get-Command $outil -ErrorAction SilentlyContinue)) { Write-Error "$outil introuvable dans le PATH"; exit 1 }
}
$env:PYTHONUTF8 = '1'
& $python (Join-Path $PSScriptRoot 'pipeline.py') @args
exit $LASTEXITCODE
