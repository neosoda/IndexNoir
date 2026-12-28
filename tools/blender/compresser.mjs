// Compresse le GLB (WebP + meshopt) en deux qualités, et les textures partagées avec la scène.
// Usage : node tools/blender/compresser.mjs
import { execFileSync } from 'node:child_process';
import { mkdirSync, statSync } from 'node:fs';
import sharp from 'sharp';

const T = 'tools/blender/travail';
const S = 'public/scene';
mkdirSync(S, { recursive: true });

for (const [nom, taille] of [['grimoire', 1536], ['grimoire-leger', 768]]) {
  execFileSync(process.execPath, [
    'node_modules/@gltf-transform/cli/bin/cli.js', 'optimize', `${T}/grimoire.glb`, `${S}/${nom}.glb`,
    '--compress', 'meshopt', '--texture-compress', 'webp', '--texture-size', String(taille),
    '--flatten', 'false', '--join', 'false', '--instance', 'false', '--simplify', 'false', '--palette', 'false',
  ], { stdio: 'inherit' });
}

const img = async (src, dst, w, q = 80) => sharp(`${T}/${src}.png`).resize({ width: w }).webp({ quality: q }).toFile(`${S}/${dst}.webp`);
await img('fond', 'fond', 2048, 82);
await img('fond', 'fond-leger', 1024, 78);
await img('papier_couleur', 'papier', 1024, 82);
await img('papier_normale', 'papier-normale', 512, 80);
await img('tranche_couleur', 'tranche', 1024, 82);
await img('tranche_normale', 'tranche-normale', 512, 85);
await sharp(`${T}/portrait.png`).resize({ width: 1920 }).webp({ quality: 82 }).toFile(`${S}/portrait.webp`);
await sharp(`${T}/portrait.png`).resize({ width: 960 }).webp({ quality: 80 }).toFile(`${S}/portrait-960.webp`);
for (const f of ['grimoire.glb', 'grimoire-leger.glb', 'fond.webp', 'portrait.webp']) console.log(f, Math.round(statSync(`${S}/${f}`).size / 1024), 'Ko');
