"""Découpe la Pseudomonarchia (texte latin de 1577, transcription J. H. Peterson) en notices."""
import json, re
from pathlib import Path
T = Path(__file__).resolve().parents[3] / 'corpus/textes'
s = (T / 'ea_weyer.txt').read_text()
s = s[s.index('Primus Rex, qui est de potestate') - 200:]
blocs, noms = [], []
for i, b in enumerate(re.split(r'\[§ ?\d+\.\]', s)):
    latin = re.split(r'\n ?\[\d+\]', b)[0]
    latin = re.sub(r'\[\d+\]', '', latin)
    latin = latin.split(' Their first')[0]  # traduction de Scot intercalée après le premier article
    latin = re.sub(r'(?<=[a-zæœë])\d+', '', re.sub(r'\s+', ' ', latin)).strip()
    if i == 0:
        latin = latin[latin.index('Primus Rex'):]
    blocs.append(latin.split(' Their first')[0])  # traduction de Scot intercalée après le premier article
json.dump(blocs, open(T / 'weyer.json', 'w'), ensure_ascii=False, indent=0)
if __name__ == '__main__':
    print(len(blocs))
    for i, l in enumerate(blocs, 1):
        print(f"{i}|{l[:70]}")
