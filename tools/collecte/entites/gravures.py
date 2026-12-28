"""Propose, pour les fiches tirées du Dictionnaire infernal, la gravure située sous la tête de notice.
Écrit corpus/textes/gravures_candidates.json et des planches de contrôle : rien n'entre sans relecture à l'œil
(la liste retenue est tools/collecte/entites/gravures.tsv)."""
import io, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
T = RACINE / 'corpus/textes'
sys.path.insert(0, str(ICI))
from dico_selection import charger
E = json.load(open(RACINE / 'src/content/entites.json'))
notices = {(n['vue'], n['tete'].split(' ')[0]): n for n in charger()}
tetes = json.load(open(T / 'dico_notices.json'))
photos = json.load(open(T / 'dico_photos.json'))
vues = json.load(open(RACINE / 'public/iiif/dictionnaire-infernal.json'))['vues']

def nu(s): return re.sub(r'[^a-z]', '', s.lower())
fiches = {}
for i, e in E.items():
    if e['gravure']:
        continue
    for a in e['attestations']:
        if a['source'] == 'dico':
            fiches[i] = (a['vue'], e)
cand = {}
for vue, v in photos.items():
    vue = int(vue); W, H = v['W'], v['H']
    for b in v['p']:
        w, h = b[2] - b[0], b[3] - b[1]
        if w > .9 * W or w < .2 * W or h < .1 * H:
            continue
        col = (b[0] + b[2]) / 2 > W / 2
        # têtes de la même colonne, sur la page, situées au-dessus du bas de la gravure
        t = [n for n in tetes if n['vue'] == vue and n['xy'] and (n['xy'][0] > W * .48) == col and n['xy'][1] < b[3]]
        if not t:
            continue
        proche = max(t, key=lambda n: n['xy'][1])
        nom = proche['tete'].split(' ')[0]
        for i, (fv, e) in fiches.items():
            if fv == vue and nu(nom) in {nu(e['nom']), *map(nu, e.get('variantes', []))}:
                cand[i] = {'vue': vue, 'cadre': [round(b[0] / W, 4), round(b[1] / H, 4), round(w / W, 4), round(h / H, 4)]}
json.dump(cand, open(T / 'gravures_candidates.json', 'w'))
print(len(cand), 'candidates')

def vignette(t):
    i, g = t
    x, y, w, h = (round(c * 100, 3) for c in g['cadre'])
    u = f"{vues[g['vue']]['s']}/pct:{x},{y},{w},{h}/!300,300/0/default.jpg"
    for essai in range(5):
        try:
            return i, Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'IndexNoir/1.0'}), timeout=45).read())).convert('L')
        except Exception:
            pass
    return i, None
with ThreadPoolExecutor(8) as p:
    res = list(p.map(vignette, cand.items()))
par = 30
for k in range(0, len(res), par):
    pl = Image.new('L', (6 * 300, 5 * 330), 255); d = ImageDraw.Draw(pl)
    for j, (i, im) in enumerate(res[k:k + par]):
        x, y = (j % 6) * 300, (j // 6) * 330
        if im:
            pl.paste(im, (x, y + 28))
        d.text((x + 4, y + 6), f'{k + j} {i}', fill=0, font_size=20)
    pl.save(T / f'planche_{k // par}.jpg', quality=70)
print('planches', (len(res) + par - 1) // par)
