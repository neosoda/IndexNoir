import OpenSeadragon from 'openseadragon';
import { useEffect, useRef, useState, type RefObject } from 'react';
import type { Vue } from './donnees';

interface Props { vue?: Vue; etiquette: string; source?: string; contraste?: number; clarte?: number; refViewer?: RefObject<OpenSeadragon.Viewer | null>; surBouge?: (v: OpenSeadragon.Viewer) => void }

/** Zoom profond : IIIF par tuiles, avec repli sur une image simple si l'établissement ne publie pas ses tuiles. */
export function Visionneuse({ vue, etiquette, source, contraste = 100, clarte = 100, refViewer, surBouge }: Props) {
  const boite = useRef<HTMLDivElement>(null);
  const v = useRef<OpenSeadragon.Viewer | null>(null);
  const bouge = useRef(surBouge);
  bouge.current = surBouge;
  const [etat, setEtat] = useState<'charge' | 'pret' | 'panne'>('charge');
  const [essai, setEssai] = useState(0);

  useEffect(() => {
    const viewer = OpenSeadragon({
      element: boite.current!, showNavigationControl: false, drawer: 'canvas', crossOriginPolicy: false,
      minZoomImageRatio: 0.7, maxZoomPixelRatio: 3, visibilityRatio: 0.5, animationTime: 0.6, springStiffness: 9,
      gestureSettingsMouse: { clickToZoom: false, dblClickToZoom: true }, gestureSettingsTouch: { pinchRotate: true },
    });
    v.current = viewer;
    if (refViewer) refViewer.current = viewer;
    const canevas = viewer.canvas as HTMLElement;
    canevas.setAttribute('role', 'application');
    canevas.setAttribute('aria-label', `${etiquette}. Flèches pour se déplacer, plus et moins pour zoomer, zéro pour tout voir.`);
    viewer.addHandler('viewport-change', () => bouge.current?.(viewer));
    return () => { viewer.destroy(); v.current = null; if (refViewer) refViewer.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const viewer = v.current;
    if (!viewer || !vue) return;
    setEtat('charge');
    let repli = !vue.service;
    const ouvrir = (tileSource: unknown) => viewer.open({ tileSource } as OpenSeadragon.TileSourceSpecifier);
    const simple = () => ouvrir({ type: 'image', url: vue.service ? `${vue.service}/full/1200,/0/default.jpg` : vue.image! });
    const ok = () => setEtat('pret');
    const ko = () => { if (repli) setEtat('panne'); else { repli = true; simple(); } };
    viewer.addHandler('open', ok);
    viewer.addHandler('open-failed', ko);
    if (vue.service) ouvrir(`${vue.service}/info.json`); else simple();
    return () => { viewer.removeHandler('open', ok); viewer.removeHandler('open-failed', ko); };
  }, [vue?.service, vue?.image, essai]);

  return (
    <div className="visionneuse" data-etat={etat}>
      <div ref={boite} className="toile" style={{ filter: contraste === 100 && clarte === 100 ? undefined : `contrast(${contraste}%) brightness(${clarte}%)` }} />
      {etat === 'charge' && <p className="voile outil" role="status">Demande de l’image à l’établissement…</p>}
      {etat === 'panne' && (
        <div className="voile outil" role="alert">
          <p>L’établissement n’a pas envoyé cette image. Ses serveurs sont parfois saturés quelques minutes.</p>
          <p className="gestes"><button type="button" className="bouton" onClick={() => setEssai((n) => n + 1)}>Redemander l’image</button>{source && <a className="bouton" href={source} target="_blank" rel="noopener">Ouvrir la notice d’origine</a>}</p>
        </div>
      )}
    </div>
  );
}
