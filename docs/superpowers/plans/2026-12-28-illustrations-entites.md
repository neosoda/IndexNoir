# Illustrations des entités : plan

> Exécution : superpowers:executing-plans, dans la session.

**But :** 116 fiches illustrées.
**Architecture :** cadres relevés dans `tools/collecte/illustrations.json`, découpe par `illustrations.py`, affichage déduit de `images.json` par une fonction unique.
**Spec :** `docs/superpowers/specs/2026-12-28-illustrations-entites-design.md`

## Contraintes

- Le trait n'est pas redessiné. Vues comptées à partir de zéro.
- Chaque découpe est regardée (guide éditorial).
- Phrases courtes, pas de tiret cadratin.

## Points à surveiller

- Numéro de sceau différent du numéro d'esprit (certains ont deux sceaux) : lire le nom sur l'anneau.
- Orthographe de 1906 différente de la fiche.
- Extrait large et bas : lisible sur téléphone.

## Tâches

1. **Contrôle d'abord** : `contenu.mjs` refuse une entité sans `e/<id>` ni `x/<id>` dans `images.json`. Attendu avant découpe : 83 défauts.
2. **Découpe** : sections `sceaux`, `caracteres`, `extraits` de `illustrations.json` (`{id: {doc, vue, cadre:[x,y,l,h]}}`, fractions). `e/` détouré, `x/` en couleur. Vérification : planche contact regardée.
3. **Affichage** : `illustration(id)` dans `src/lib/images.ts` rend `{petite, grande, l, h, ls, hs, doc, vue, type}` ; fiche et encyclopédie l'utilisent. Vérification : `npm run build`, `npm run verifier`, captures.
4. **Documentation** : README et guide éditorial.
