"""Télécharge dans corpus/textes (hors Git) les textes dont les fiches sont tirées.

    python3 tools/collecte/entites/recuperer.py [dossier]

Ne télécharge que ce qui manque. Sources publiques uniquement : Internet Archive et Esoteric Archives.
"""
import html, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

T = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / 'corpus' / 'textes'
EA = 'https://www.esotericarchives.com/'
PAGES = {n: f'solomon/{n}.htm' for n in ('goetia', 'theurgia', 'paulina', 'weyer', 'arbatel', 'heptamer', 'testamen', 'gv', 'grand', 'almadel')}
# fichier local : (identifiant Internet Archive, suffixe du fichier voulu)
IA = {
    'dico1863_djvu.xml': ('McGillLibrary-104434-147', '_djvu.xml'),
    'dico_hocr.html': ('McGillLibrary-104434-147', '_hocr.html'),
    'enoch.txt': ('book-of-enoch_1917', '_djvu.txt'),
    'thompson1.txt': ('b24876069_0001', '_djvu.txt'),
    'thompson2.txt': ('b24876069_0002', '_djvu.txt'),
    'lane.txt': ('arabiansocietyin00laneuoft', '_djvu.txt'),
    'budge1.txt': ('cu31924092320500', '_djvu.txt'),
    'budge2.txt': ('cu31924092320518', '_djvu.txt'),
}

def lire(url):
    for essai in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'IndexNoir/1.0'}), timeout=120).read()
        except OSError:
            if essai == 3:
                raise
            time.sleep(5 * 2 ** essai)

def en_texte(b):
    try:
        s = b.decode('utf-8')
    except UnicodeDecodeError:
        s = b.decode('cp1252', 'replace')
    s = re.sub(r'(?is)<(script|style|head)\b.*?</\1>', '', s)
    s = re.sub(r'(?i)</?(p|br|div|h\d|li|tr|table|blockquote|hr|dt|dd)\b[^>]*>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s))
    return re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t\r\xa0]+', ' ', s))

def photos(hocr):
    """Cadres des illustrations repérés par la reconnaissance de caractères, page par page."""
    out = {}
    for i, bloc in enumerate(hocr.split('<div class="ocr_page"')[1:]):
        dim = re.search(r'bbox 0 0 (\d+) (\d+)', bloc)
        cadres = [[int(v) for v in m] for m in re.findall(r'class="ocr_photo"[^>]*?bbox (\d+) (\d+) (\d+) (\d+)', bloc)]
        if dim and cadres:
            out[i] = {'W': int(dim[1]), 'H': int(dim[2]), 'p': cadres}
    return out

T.mkdir(parents=True, exist_ok=True)
for nom, chemin in PAGES.items():
    f = T / f'ea_{nom}.txt'
    if not f.exists():
        f.write_text(en_texte(lire(EA + chemin)))
        print(f.name)
for nom, (ident, suffixe) in IA.items():
    f = T / nom
    if f.exists():
        continue
    fichiers = json.loads(lire(f'https://archive.org/metadata/{ident}'))['files']
    voulu = next(x['name'] for x in fichiers if x['name'].endswith(suffixe))
    f.write_bytes(lire(f'https://archive.org/download/{ident}/{urllib.parse.quote(voulu)}'))
    print(f.name)
if not (T / 'dico_photos.json').exists():
    (T / 'dico_photos.json').write_text(json.dumps(photos((T / 'dico_hocr.html').read_text(errors='replace'))))
    print('dico_photos.json')
