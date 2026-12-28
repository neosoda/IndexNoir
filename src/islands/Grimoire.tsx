import { Canvas, useFrame, useLoader, useThree, type ThreeEvent } from '@react-three/fiber';
import { Environment, Lightformer, PerformanceMonitor } from '@react-three/drei';
import gsap from 'gsap';
import { Component, Suspense, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { DemiBloc, Feuille, T, gammaDe } from '@/scripts/scene/feuillets';
import { Atelier, preparer, type Page, type Salle } from '@/scripts/scene/pages';

/** État animé, partagé avec GSAP hors de React. */
const neuf = () => ({ lumiere: 0, entree: 0, fermoirs: 0, plat: 0, bloc: 0, ouvert: 0, cote: 1, defile: 0, feuilles: [0, 0, 0, 0, 0], tourne: -1, sens: 1, sx: 0, sy: 0 });
type Etat = ReturnType<typeof neuf>;
interface Tour { de: number; vers: number }

const PI = Math.PI;
const LAMPE = new THREE.Vector3(-2.1, 3.1, -1.9);

function Livre({ etat, leger, atelier, planche, tour, surPage, surOuvrir, chauffer, pret }: { etat: RefObject<Etat>; leger: boolean; atelier: Atelier; planche: number; tour: Tour | null; surPage: (p: { href?: string; aller?: number; texte: string } | null, clic: boolean) => void; surOuvrir: () => void; chauffer: () => void; pret: () => void }) {
  const gltf = useLoader(GLTFLoader, leger ? '/scene/grimoire-leger.glb' : '/scene/grimoire.glb', (l) => l.setMeshoptDecoder(MeshoptDecoder));
  const [tranche, trancheN, papier, papierN, fond] = useLoader(THREE.TextureLoader, ['/scene/tranche.webp', '/scene/tranche-normale.webp', '/scene/papier.webp', '/scene/papier-normale.webp', leger ? '/scene/fond-leger.webp' : '/scene/fond.webp']);
  const { gl, scene, camera, invalidate } = useThree();
  const o = useMemo(() => {
    const s = gltf.scene, n = (x: string) => s.getObjectByName(x)!;
    s.traverse((m) => { if ((m as THREE.Mesh).isMesh) { const k = m as THREE.Mesh; k.castShadow = k.receiveShadow = true; const mt = k.material as THREE.MeshStandardMaterial; for (const t of [mt.map, mt.normalMap, mt.roughnessMap]) if (t) t.anisotropy = 8; mt.envMapIntensity = 0.55; } });
    const verre = n('loupe_verre') as THREE.Mesh;
    verre.castShadow = false;
    verre.material = new THREE.MeshPhysicalMaterial({ color: '#fff', transparent: true, opacity: 0.13, roughness: 0.04, metalness: 0, clearcoat: 1, envMapIntensity: 1.6 });
    const fermoirs = ['fermoir_haut', 'fermoir_bas'].map((nom) => {
      const f = n(nom), pivot = new THREE.Group();
      pivot.position.set(1.073, 0.036, f.position.z);
      f.parent!.add(pivot); pivot.attach(f);
      return pivot;
    });
    return { s, avant: n('plat_avant'), dos: n('dos'), fermoirs };
  }, [gltf]);

  const m = useMemo(() => {
    for (const t of [tranche, papier, fond]) { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; }
    for (const t of [tranche, trancheN]) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    // Le verso d'une feuille vierge se lit en miroir, comme le papier des pages de gauche.
    const miroir = papier.clone(); miroir.wrapS = THREE.RepeatWrapping; miroir.repeat.x = -1; miroir.offset.x = 1;
    const page = (map: THREE.Texture) => new THREE.MeshStandardMaterial({ map, normalMap: papierN, normalScale: new THREE.Vector2(0.5, 0.5), roughness: 0.92, shadowSide: THREE.DoubleSide, envMapIntensity: 0.4 });
    return {
      bloc: new THREE.MeshStandardMaterial({ map: tranche, normalMap: trancheN, roughness: 0.95, side: THREE.DoubleSide, envMapIntensity: 0.3 }),
      droite: page(papier), gauche: page(miroir), recto: page(papier), verso: page(miroir), vierge: page(papier), viergeV: page(miroir),
    };
  }, [tranche, trancheN, papier, papierN, fond]);
  const g = useMemo(() => ({ bg: new DemiBloc(true), bd: new DemiBloc(false), pd: new Feuille(), pg: new Feuille(), vol: new Feuille(), libres: Array.from({ length: 5 }, () => new Feuille()) }), []);
  const refs = { pd: useRef<THREE.Mesh>(null), pg: useRef<THREE.Mesh>(null), vr: useRef<THREE.Mesh>(null), vv: useRef<THREE.Mesh>(null), libres: useRef<THREE.Group>(null), lampe: useRef<THREE.SpotLight>(null) };
  const courantes = useRef<{ g?: Page; d?: Page }>({});
  const dernier = useRef({ bloc: -1, tourne: -2, libre: false });
  const cible = useMemo(() => { const c = new THREE.Object3D(); c.position.set(0.42, 0, 0.05); return c; }, []);

  // Textures : pendant un tour, la feuille volante porte le recto quitté et le verso découvert.
  // Textures et feuille volante changent dans la même tâche : aucune image intermédiaire n'est visible.
  useLayoutEffect(() => {
    const mettre = (mat: THREE.MeshStandardMaterial, p: Page) => { mat.map = p.texture; mat.needsUpdate = true; };
    if (tour) {
      const [a, b] = tour.vers > tour.de ? [tour.de, tour.vers] : [tour.vers, tour.de];
      mettre(m.recto, atelier.page(a, 'd')); mettre(m.verso, atelier.page(b, 'g'));
      mettre(m.gauche, atelier.page(a, 'g')); mettre(m.droite, atelier.page(b, 'd'));
      courantes.current = {};
      etat.current.tourne = tour.vers > tour.de ? 0 : 1;
    } else {
      const p = { g: atelier.page(planche, 'g'), d: atelier.page(planche, 'd') };
      mettre(m.gauche, p.g); mettre(m.droite, p.d);
      courantes.current = p;
      etat.current.tourne = -1;
      // Les pages voisines sont composées et envoyées à la carte graphique pendant que le lecteur lit.
      let fini = false;
      const suite = setTimeout(async () => { for (const k of [planche + 1, planche - 1]) for (const c of ['g', 'd'] as const) if (!fini && k >= 0 && k < atelier.nombre) { const q = atelier.page(k, c); await q.prete; if (!fini) gl.initTexture(q.texture); await new Promise((f) => setTimeout(f, 60)); } }, etat.current.ouvert > 0 ? 300 : 4200);
      return () => { fini = true; clearTimeout(suite); };
    }
  }, [planche, tour, atelier, m, etat, gl]);

  // Ombrages compilés et textures envoyées d'avance, puis quelques images rendues derrière le noir : le livre n'apparaît qu'une fois la scène fluide.
  const chauffe = useRef(0);
  useEffect(() => {
    let fini = false;
    gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = true;
    const p = [atelier.page(0, 'g'), atelier.page(0, 'd')];
    Promise.all([gl.compileAsync(scene, camera), ...p.map((x) => x.prete)]).catch(() => {}).then(() => {
      if (fini) return;
      for (const x of p) gl.initTexture(x.texture);
      chauffer(); invalidate();
    });
    return () => { fini = true; };
  }, [gl, scene, camera, atelier, chauffer, invalidate]);

  useFrame(() => {
    if (chauffe.current < 6 && ++chauffe.current === 6) pret();
    const e = etat.current, d = dernier.current;
    const vole = e.tourne >= 0, libre = e.bloc > 0 && e.feuilles.some((t) => t > 0 && t < 1);
    const somme = e.bloc + e.plat * 10 + e.fermoirs * 100;
    if (somme !== d.bloc || libre || d.libre) {
      d.libre = libre;
      const L = gammaDe(e.bloc);
      o.avant.position.set(T * Math.cos(L), T * Math.sin(L), 0);
      o.avant.rotation.z = e.plat;
      o.dos.rotation.z = L - PI / 2;
      o.dos.scale.x = 1 - 0.5 * (e.bloc / PI);
      // Le fermoir s'écarte, puis se couche dans le prolongement du plat ouvert.
      o.fermoirs.forEach((f, i) => (f.rotation.z = e.fermoirs * 0.95 + (e.plat / PI) * 0.62 + i * 0.03 * e.fermoirs));
      g.bg.poser(e.bloc); g.bd.poser(e.bloc);
      g.pd.poser(0, e.bloc); g.pg.poser(1, e.bloc);
      g.libres.forEach((f, i) => { const t = e.feuilles[i], v = t > 0 && t < 1; refs.libres.current!.children[i].visible = v; if (v) f.poser(t, e.bloc, 0.0018 + (4 - i) * 0.0006, 0.0018 + i * 0.0006, i * 1.9); });
      // Tant que les feuillets défilent, les deux piles montrent du papier vierge ; le dernier feuillet découvre la table et porte le titre.
      refs.pd.current!.material = e.feuilles[4] > 0 ? m.droite : m.vierge;
      refs.pg.current!.material = e.feuilles[4] < 1 ? m.viergeV : m.gauche;
      gl.shadowMap.needsUpdate = true;
      d.bloc = somme;
    }
    const v = refs.vr.current!.visible = refs.vv.current!.visible = vole;
    if (v) { g.vol.poser(e.tourne, e.bloc, 0.0018, 0.0018, 2.4); gl.shadowMap.needsUpdate = true; }
    else if (d.tourne >= 0) gl.shadowMap.needsUpdate = true;
    d.tourne = e.tourne;
    refs.pd.current!.visible = refs.pg.current!.visible = e.bloc > 0.02;
    refs.lampe.current!.intensity = (215 - 95 * e.ouvert) * e.lumiere * (1 - e.defile * 0.85);
    refs.lampe.current!.angle = 0.33 + 0.2 * e.ouvert;
  });

  const viser = (ev: ThreeEvent<PointerEvent | MouseEvent>, cote: 'g' | 'd', clic: boolean) => {
    if (etat.current.ouvert < 0.95 || !ev.uv) return;
    ev.stopPropagation();
    const p = courantes.current[cote];
    if (!p) return;
    const { x, y } = ev.uv, n = p.zones.findIndex((z) => x >= z.x - 0.02 && x <= z.x + z.w + 0.02 && 1 - y >= z.y && 1 - y <= z.y + z.h);
    p.designer(n);
    courantes.current[cote === 'g' ? 'd' : 'g']?.designer(-1);
    surPage(n < 0 ? null : p.zones[n], clic);
  };
  const quitter = () => { courantes.current.g?.designer(-1); courantes.current.d?.designer(-1); surPage(null, false); };
  const ouvrir = (ev: ThreeEvent<MouseEvent>) => { if (etat.current.ouvert === 0) { ev.stopPropagation(); surOuvrir(); } };

  return (
    <>
      <primitive object={cible} />
      <spotLight ref={refs.lampe} position={LAMPE} target={cible} color="#ffcf9e" angle={0.33} penumbra={1} decay={2} intensity={0} castShadow shadow-mapSize={leger ? 1024 : 2048} shadow-bias={-0.0003} shadow-normalBias={0.012} shadow-radius={5} shadow-camera-near={1.5} shadow-camera-far={7} />
      <primitive object={o.s} onClick={ouvrir} onPointerOver={() => { if (etat.current.ouvert === 0) document.body.style.cursor = 'pointer'; }} onPointerOut={() => { document.body.style.cursor = ''; }} />
      <mesh geometry={g.bd.geometrie} material={m.bloc} castShadow receiveShadow onClick={ouvrir} />
      <mesh geometry={g.bg.geometrie} material={m.bloc} castShadow receiveShadow onClick={ouvrir} />
      <mesh geometry={g.bg.garde} material={m.vierge} castShadow receiveShadow raycast={() => null} />
      <mesh ref={refs.pd} geometry={g.pd.recto} material={m.droite} receiveShadow castShadow onPointerMove={(e) => viser(e, 'd', false)} onPointerOut={quitter} onClick={(e) => viser(e, 'd', true)} />
      <mesh ref={refs.pg} geometry={g.pg.verso} material={m.gauche} receiveShadow castShadow onPointerMove={(e) => viser(e, 'g', false)} onPointerOut={quitter} onClick={(e) => viser(e, 'g', true)} />
      <mesh ref={refs.vr} geometry={g.vol.recto} material={m.recto} castShadow receiveShadow visible={false} raycast={() => null} />
      <mesh ref={refs.vv} geometry={g.vol.verso} material={m.verso} receiveShadow visible={false} raycast={() => null} />
      <group ref={refs.libres}>{g.libres.map((f, i) => (
        <group key={i} visible={false}>
          <mesh geometry={f.recto} material={m.vierge} castShadow receiveShadow raycast={() => null} />
          <mesh geometry={f.verso} material={i === 4 ? m.gauche : m.viergeV} receiveShadow raycast={() => null} />
        </group>
      ))}</group>
      <mesh position={[0.4, 1.5, -5.2]}><planeGeometry args={[15, 7.5]} /><meshBasicMaterial map={fond} color="#8d8478" fog={false} /></mesh>
    </>
  );
}

/** Poussière suspendue : visible seulement là où passe la lumière. */
function Poussiere({ etat, n }: { etat: RefObject<Etat>; n: number }) {
  const geo = useMemo(() => { const g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), a = new Float32Array(n); for (let i = 0; i < n; i++) { p.set([-1.9 + Math.random() * 3.6, Math.random() * 2.1, -1.7 + Math.random() * 3.2], i * 3); a[i] = Math.random(); } g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('a', new THREE.BufferAttribute(a, 1)); return g; }, [n]);
  const mat = useMemo(() => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: { value: 0 }, k: { value: 0 }, r: { value: 1 }, lampe: { value: LAMPE }, axe: { value: new THREE.Vector3(0.3, 0, 0.02).sub(LAMPE).normalize() } },
    vertexShader: `attribute float a; uniform float t,r; uniform vec3 lampe,axe; varying float v;
      void main(){ vec3 p=position; p.x+=sin(t*.11+a*40.)*.16+t*.006; p.y+=sin(t*.07+a*70.)*.12; p.z+=cos(t*.09+a*55.)*.14; p.x=mod(p.x+1.9,3.6)-1.9;
      vec3 d=p-lampe; float c=dot(normalize(d),axe); v=smoothstep(.885,.985,c)*(.35+.65*a)*(.6+.4*sin(t*.6+a*90.));
      vec4 m=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; gl_PointSize=r*(5.+9.*a*a)/-m.z; }`,
    fragmentShader: `uniform float k; varying float v; void main(){ float d=length(gl_PointCoord-.5); float s=smoothstep(.5,.05,d); gl_FragColor=vec4(vec3(1.,.78,.52)*s*v*k*.55,1.); }`,
  }), []);
  useFrame(({ clock, viewport }) => { mat.uniforms.t.value = clock.elapsedTime; mat.uniforms.r.value = viewport.dpr; mat.uniforms.k.value = etat.current.lumiere * (1 - etat.current.ouvert * 0.6) * (1 - etat.current.defile); });
  return <points geometry={geo} material={mat} raycast={() => null} />;
}

/** Faisceau : cône dont l'opacité baisse sur les bords et vers la table. */
function Faisceau({ etat }: { etat: RefObject<Etat> }) {
  const ref = useRef<THREE.Mesh>(null);
  const mat = useMemo(() => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 } },
    vertexShader: `varying vec3 n,o; varying float h; void main(){ vec4 m=modelViewMatrix*vec4(position,1.); n=normalize(normalMatrix*normal); o=normalize(-m.xyz); h=uv.y; gl_Position=projectionMatrix*m; }`,
    fragmentShader: `uniform float k; varying vec3 n,o; varying float h; void main(){ float b=pow(abs(dot(normalize(n),normalize(o))),2.6); float f=smoothstep(0.,.55,h)*smoothstep(1.,.72,h); gl_FragColor=vec4(vec3(1.,.70,.40)*b*f*k*.05,1.); }`,
  }), []);
  useEffect(() => { const bas = new THREE.Vector3(0.3, 0, 0.02), axe = LAMPE.clone().sub(bas); ref.current!.position.copy(bas).addScaledVector(axe, 0.5); ref.current!.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), axe.clone().normalize()); }, []);
  useFrame(() => { mat.uniforms.k.value = etat.current.lumiere * (1 - etat.current.ouvert * 0.75) * (1 - etat.current.defile); });
  return <mesh ref={ref} material={mat} raycast={() => null}><coneGeometry args={[1.35, 4.15, 48, 1, true]} /></mesh>;
}

const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
/** Caméra : quatre poses mélangées (pénombre, livre clos, livre ouvert, départ vers la bibliothèque). */
function Regard({ etat }: { etat: RefObject<Etat> }) {
  const { camera, size, scene } = useThree();
  const lisse = useRef({ x: 0, y: 0 });
  useFrame((_, dt) => {
    const e = etat.current, cam = camera as THREE.PerspectiveCamera, a = size.width / size.height, etroit = a < 0.95;
    const tv = Math.tan((cam.fov * PI) / 360), th = tv * a;
    const cadrer = (c: THREE.Vector3, dir: THREE.Vector3, l: number, h: number) => ({ c, p: c.clone().addScaledVector(dir.normalize(), Math.max(l / 2 / th, h / 2 / tv)) });
    const clos = cadrer(v(etroit ? 0.52 : 0.52, 0.12, etroit ? 0.0 : 0.0), v(0.27, 0.62, 1), etroit ? 1.75 : 2.6, etroit ? 1.9 : 1.62);
    const demi = v(1, 0, -0.27).normalize();
    // La composition laisse le tiers gauche au titre sur grand écran, le bas de l'écran sur téléphone.
    const dec = etroit ? v(0, -0.36, 0.12) : demi.multiplyScalar(-0.42 * Math.min(1, a / 1.6));
    clos.c.add(dec); clos.p.add(dec);
    const loin = { c: clos.c.clone().add(v(0.05, 0.42, -0.3)), p: clos.p.clone().add(v(-0.9, -0.75, 0.9)) };

    const xo = etroit ? THREE.MathUtils.lerp(-0.68, 0.44, (e.cote + 1) / 2) : -0.12;
    const plat = cadrer(v(xo, 0.06, etroit ? 0.2 : 0.07), v(0, 1, 0.42), etroit ? 1.08 : 2.62, etroit ? 1.75 : 1.92);
    const p = loin.p.lerp(clos.p, e.entree).lerp(plat.p, e.ouvert), c = loin.c.lerp(clos.c, e.entree).lerp(plat.c, e.ouvert);
    // Pendant l'ouverture, un léger recul garde la couverture dressée dans le cadre.
    const dresse = Math.sin(PI * e.ouvert);
    p.addScaledVector(p.clone().sub(c).normalize(), dresse * (etroit ? 0.7 : 1.05)); c.y += dresse * 0.2; c.z -= dresse * 0.12;
    // Au défilement, la caméra recule au-dessus de la table, vers les rayonnages.
    p.add(v(0.1 * e.defile, 1.1 * e.defile, 0.9 * e.defile)); c.add(v(0, 0.9 * e.defile, -1.2 * e.defile));
    const k = 1 - Math.exp(-dt * 2.4), amp = 1 - e.ouvert * 0.75;
    lisse.current.x += (e.sx - lisse.current.x) * k; lisse.current.y += (e.sy - lisse.current.y) * k;
    p.x += lisse.current.x * 0.14 * amp; p.y -= lisse.current.y * 0.09 * amp;
    cam.position.copy(p); cam.lookAt(c);
    // Le brouillard suit la distance de cadrage, sinon le livre s'efface sur les écrans étroits.
    const f = scene.fog as THREE.Fog | null, dist = p.distanceTo(c);
    if (f) { f.near = dist + 0.8; f.far = dist + 5.2; }
  }, -1);
  return null;
}

class Filet extends Component<{ children: ReactNode; panne: () => void }, { ko: boolean }> {
  state = { ko: false };
  static getDerivedStateFromError() { return { ko: true }; }
  componentDidCatch() { this.props.panne(); }
  render() { return this.state.ko ? null : this.props.children; }
}

export default function Grimoire({ salles, total }: { salles: Salle[]; total: number }) {
  const [mode, setMode] = useState<'attente' | 'complet' | 'leger' | 'image'>('attente');
  const [phase, setPhase] = useState<'charge' | 'clos' | 'mouvement' | 'ouvert'>('charge');
  const [planche, setPlanche] = useState(0);
  const [tour, setTour] = useState<Tour | null>(null);
  const [cote, setCote] = useState<-1 | 1>(1);
  const [vu, setVu] = useState(true);
  const [chaud, setChaud] = useState(false);
  const chauffer = useCallback(() => setChaud(true), []);
  const [dpr, setDpr] = useState(1);
  const [sous, setSous] = useState('');
  const etat = useRef<Etat>(neuf());
  const ligne = useRef<gsap.core.Timeline | null>(null);
  const envol = useRef<gsap.core.Tween | null>(null);
  /** Geste reçu pendant un tour de page : la page finit plus vite, puis il est exécuté. */
  const suivant = useRef<{ fermer?: boolean; pas?: number; aller?: number; arrivee?: -1 | 1 } | null>(null);
  const section = useRef<HTMLElement | null>(null);
  const racine = useRef<HTMLDivElement>(null);
  const etroit = () => innerWidth / innerHeight < 0.95;

  const image = useCallback(() => { setMode('image'); document.querySelector('#grimoire')?.setAttribute('data-etat', 'image'); }, []);
  useEffect(() => {
    section.current = document.querySelector('#grimoire');
    const c = document.createElement('canvas').getContext('webgl2');
    c?.getExtension('WEBGL_lose_context')?.loseContext();
    if (!c || matchMedia('(prefers-reduced-motion: reduce)').matches || (navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return image();
    const petit = matchMedia('(max-width: 60rem), (pointer: coarse)').matches || ((navigator as { deviceMemory?: number }).deviceMemory ?? 8) <= 4;
    setDpr(Math.min(devicePixelRatio, petit ? 1.5 : 1.75));
    preparer().then(() => setMode(petit ? 'leger' : 'complet'), image);
  }, [image]);

  const atelier = useMemo(() => new Atelier(salles, total, mode === 'leger' ? 0.8 : 1, 8), [salles, total, mode]);
  useEffect(() => () => atelier.liberer(), [atelier]);
  useEffect(() => { section.current?.setAttribute('data-etat', mode === 'image' ? 'image' : phase); }, [phase, mode]);

  const pret = useCallback(() => {
    setPhase((p) => (p === 'charge' ? 'clos' : p));
    const e = etat.current;
    if (e.entree === 0) gsap.timeline().to(e, { lumiere: 1, duration: 3.4, ease: 'power2.inOut' }, 0.25).to(e, { entree: 1, duration: 5.2, ease: 'power3.out' }, 0);
  }, []);

  const ouvrir = useCallback((k = 0) => {
    const e = etat.current;
    if (e.ouvert > 0 || ligne.current?.isActive()) return;
    setPlanche(k); setPhase('mouvement'); setCote(1); e.cote = 1;
    e.feuilles = [0, 0, 0, 0, 0];
    const t = gsap.timeline({ onComplete: () => setPhase('ouvert') });
    t.to(e, { fermoirs: 1, duration: 0.75, ease: 'back.out(1.3)' }, 0)
      .to(e, { ouvert: 1, duration: 3.3, ease: 'power2.inOut' }, 0.35)
      .to(e, { plat: PI, duration: 2.5, ease: 'power2.inOut' }, 0.5)
      .to(e, { bloc: PI, duration: 2.6, ease: 'power2.inOut' }, 0.68);
    e.feuilles.forEach((_, i) => t.to(e.feuilles, { [i]: 1, duration: 1.15, ease: 'sine.inOut' }, 1.75 + i * 0.26));
    ligne.current = t;
  }, []);
  const patienter = (quoi: typeof suivant.current) => { suivant.current = quoi; envol.current?.timeScale(2.4); };
  const fermer = useCallback(() => {
    if (phase !== 'ouvert') return;
    if (tour) return patienter({ fermer: true });
    setPhase('mouvement'); setSous(''); document.body.style.cursor = '';
    ligne.current?.eventCallback('onReverseComplete', () => { setPhase('clos'); setPlanche(0); document.querySelector<HTMLElement>('[data-ouvrir]')?.focus({ preventScroll: true }); }).timeScale(1.5).reverse();
  }, [phase, tour]);

  const aller = useCallback((k: number, arrivee: -1 | 1 = 1) => {
    if (phase !== 'ouvert' || k < 0 || k >= atelier.nombre) return;
    if (tour) return patienter({ aller: k, arrivee });
    if (k === planche) return;
    setSous(''); document.body.style.cursor = '';
    setTour({ de: planche, vers: k });
    if (etroit()) gsap.to(etat.current, { cote: arrivee, duration: 1.1, ease: 'power2.inOut' });
    setCote(arrivee);
  }, [phase, tour, planche, atelier]);
  // La feuille ne se lève qu'une fois les deux pages d'arrivée peintes (au plus une demi-seconde d'attente).
  useEffect(() => {
    if (!tour) return;
    let fini = false;
    const { de, vers } = tour, avant = vers > de;
    Promise.race([Promise.all([atelier.page(vers, 'g').prete, atelier.page(vers, 'd').prete]), new Promise((f) => setTimeout(f, 500))]).then(() => {
      if (fini) return;
      envol.current = gsap.fromTo(etat.current, { tourne: avant ? 0 : 1 }, { tourne: avant ? 1 : 0, duration: 1.25, ease: 'sine.inOut', delay: 0.05, immediateRender: false, onComplete: () => { envol.current = null; setPlanche(vers); setTour(null); } });
      if (suivant.current) envol.current.timeScale(2.4);
    });
    return () => { fini = true; };
  }, [tour, atelier]);
  // Sur téléphone on lit une page à la fois : on passe d'abord en regard, puis on tourne.
  const pas = useCallback((s: -1 | 1) => {
    if (tour) return patienter({ pas: (suivant.current?.pas ?? 0) + s });
    if (etroit() && cote !== s) { setCote(s); gsap.to(etat.current, { cote: s, duration: 0.8, ease: 'power2.inOut' }); return; }
    aller(planche + s, etroit() ? (-s as -1 | 1) : 1);
  }, [aller, cote, planche, tour]);
  useEffect(() => {
    const s = suivant.current;
    if (tour || phase !== 'ouvert' || !s) return;
    suivant.current = null;
    if (s.fermer) fermer(); else if (s.pas) { if (etroit() || Math.abs(s.pas) === 1) pas(s.pas > 0 ? 1 : -1); else aller(Math.min(atelier.nombre - 1, Math.max(0, planche + s.pas))); } else if (s.aller !== undefined) aller(s.aller, s.arrivee);
  }, [tour, phase, fermer, pas, aller, planche, atelier]);
  // Le clavier suit le livre : le bouton d'ouverture disparaît, le suivant prend sa place.
  useEffect(() => {
    if (phase !== 'ouvert') return;
    atelier.prevoir();
    if (document.activeElement === document.body || document.activeElement?.closest('.titre')) racine.current?.querySelector<HTMLElement>('[data-suivante]')?.focus({ preventScroll: true });
  }, [phase, atelier]);

  useEffect(() => {
    const b = document.querySelector<HTMLButtonElement>('[data-ouvrir]');
    if (!b) return;
    const f = () => ouvrir();
    b.addEventListener('click', f);
    b.disabled = phase === 'charge';
    return () => b.removeEventListener('click', f);
  }, [ouvrir, phase]);
  useEffect(() => {
    if (phase !== 'ouvert') return;
    const f = (ev: KeyboardEvent) => {
      if ((ev.target as HTMLElement).closest('input, textarea, select, dialog[open]') || etat.current.defile > 0.4) return;
      if (ev.key === 'ArrowRight') pas(1); else if (ev.key === 'ArrowLeft') pas(-1); else if (ev.key === 'Escape') fermer();
    };
    addEventListener('keydown', f);
    return () => removeEventListener('keydown', f);
  }, [phase, pas, fermer]);
  useEffect(() => {
    const s = section.current;
    if (!s) return;
    const defiler = () => { const r = s.getBoundingClientRect(), p = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - innerHeight))); etat.current.defile = p * p * (3 - 2 * p); s.style.setProperty('--p', p.toFixed(3)); };
    const bouger = (ev: PointerEvent) => { if (ev.pointerType === 'mouse') { etat.current.sx = (ev.clientX / innerWidth) * 2 - 1; etat.current.sy = (ev.clientY / innerHeight) * 2 - 1; } };
    const io = new IntersectionObserver(([x]) => setVu(x.isIntersecting));
    io.observe(s); defiler();
    addEventListener('scroll', defiler, { passive: true }); addEventListener('resize', defiler); addEventListener('pointermove', bouger, { passive: true });
    return () => { io.disconnect(); removeEventListener('scroll', defiler); removeEventListener('resize', defiler); removeEventListener('pointermove', bouger); };
  }, []);
  // Balayage horizontal pour tourner la page au doigt.
  const doigt = useRef<{ x: number; y: number } | null>(null);
  const glisse = useRef(false);

  const surPage = useCallback((z: { href?: string; aller?: number; texte: string } | null, clic: boolean) => {
    document.body.style.cursor = z ? 'pointer' : '';
    setSous(z?.texte ?? '');
    if (clic && z && !glisse.current) { if (z.href) location.assign(z.href); else if (z.aller) aller(z.aller, etroit() ? -1 : 1); }
  }, [aller]);

  if (mode === 'attente' || mode === 'image') return null;
  // Les commandes suivent la page d'arrivée dès le début du tour.
  const page = tour?.vers ?? planche, s = page > 0 ? salles[page - 1] : undefined;
  const bout = page === atelier.nombre - 1 && (!etroit() || cote === 1), debut = page === 0 && (!etroit() || cote === -1);
  return (
    <div ref={racine} className="scene" onPointerDown={(e) => { doigt.current = { x: e.clientX, y: e.clientY }; glisse.current = false; }} onPointerUp={(e) => { const d = doigt.current; doigt.current = null; if (d && phase === 'ouvert' && e.pointerType !== 'mouse' && Math.abs(e.clientX - d.x) > 45 && Math.abs(e.clientX - d.x) > 1.6 * Math.abs(e.clientY - d.y)) { glisse.current = true; pas(e.clientX < d.x ? 1 : -1); } }}>
      <Filet panne={image}>
        <Canvas shadows="percentage" dpr={dpr} frameloop={vu && chaud ? 'always' : 'never'} camera={{ fov: 27, near: 0.1, far: 30, position: [1, 2, 4] }} gl={{ antialias: true, powerPreference: 'high-performance', toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.05 }} aria-hidden="true" tabIndex={-1} onCreated={({ gl }) => gl.domElement.addEventListener('webglcontextlost', (ev) => { ev.preventDefault(); image(); })}>
          <color attach="background" args={['#0c0d0e']} />
          <fog attach="fog" args={['#0c0d0e', 4.6, 9]} />
          <PerformanceMonitor onDecline={() => setDpr((d) => Math.max(0.75, d * 0.8))} flipflops={3} />
          <Regard etat={etat} />
          <Suspense fallback={null}>
            <Livre etat={etat} leger={mode === 'leger'} atelier={atelier} planche={planche} tour={tour} surPage={surPage} surOuvrir={ouvrir} chauffer={chauffer} pret={pret} />
          </Suspense>
          <directionalLight position={[3.4, 1.6, -2.6]} intensity={0.16} color="#9db7ff" />
          <directionalLight position={[0.9, 1.1, 3.6]} intensity={0.5} color="#ffc98a" />
          <Environment resolution={64} frames={1} environmentIntensity={0.5}>
            <Lightformer form="rect" intensity={1.6} color="#ffb676" position={[-3, 3, -2]} scale={[2, 2, 1]} />
            <Lightformer form="rect" intensity={0.5} color="#8fa9e0" position={[4, 2, -3]} scale={[3, 2, 1]} />
            <Lightformer form="rect" intensity={0.25} color="#ffce9a" position={[0, 2, 5]} scale={[6, 1.5, 1]} />
          </Environment>
          <Poussiere etat={etat} n={mode === 'leger' ? 160 : 420} />
          <Faisceau etat={etat} />
        </Canvas>
      </Filet>
      {phase === 'ouvert' && (
        <div className="pupitre">
          <p className="outil sous" aria-live="polite">{sous || (page === 0 ? 'Choisissez une salle dans la table, ou tournez la page.' : '')}</p>
          <nav className="outil" aria-label="Pages du grimoire">
            <button type="button" className="bouton" disabled={debut} onClick={() => pas(-1)}>Précédente</button>
            <label><span className="sr">Aller à une salle</span><select className="champ" value={page} onChange={(e) => aller(Number(e.target.value), etroit() ? -1 : 1)}><option value={0}>Table</option>{salles.map((x, i) => <option key={x.href} value={i + 1}>{x.nom}</option>)}</select></label>
            <button type="button" className="bouton" disabled={bout} data-suivante onClick={() => pas(1)}>Suivante</button>
            <button type="button" className="bouton fermer" onClick={fermer}>Refermer</button>
            {s && <a className="bouton bouton-plein" href={s.href}>Entrer<span className="long">dans la salle</span></a>}
          </nav>
          <ul className="miroir" aria-label={s ? `Contenu de la page ${s.nom}` : 'Table des salles'}>
            {s ? <><li><a href={s.image.href} onFocus={() => setSous(s.legende)}>{s.legende}</a></li>{s.entrees.map((x) => <li key={x.href}><a href={x.href} onFocus={() => setSous(x.t)}>{x.t}, {x.d}</a></li>)}</> : salles.map((x, i) => <li key={x.href}><button type="button" onFocus={() => setSous(x.nom)} onClick={() => aller(i + 1)}>{x.nom}</button></li>)}
          </ul>
        </div>
      )}
    </div>
  );
}
