import { useEffect, useId, useRef, type RefObject } from 'react';

type GlassMode = 'sidebar' | 'topbar';

type LiquidGlassOpticsProps = {
  targetRef: RefObject<HTMLElement | null>;
  sceneRef: RefObject<HTMLElement | null>;
  mode: GlassMode;
};

const MAP_PAD = 42;
const EDGE_DEPTH = 20;
const REFRACTION_SCALE = 16;
const displacementCache = new Map<string, string>();

const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value));

/** Build a rounded-rectangle lens map. Displacement is concentrated at the glass rim. */
function createLensMap(width: number, height: number, radius: number): string | null {
  const w = Math.max(1, Math.ceil(width));
  const h = Math.max(1, Math.ceil(height));
  const r = clamp(Math.round(radius), 0, Math.floor(Math.min(w, h) / 2));
  const key = `${w}:${h}:${r}`;
  const cached = displacementCache.get(key);
  if (cached) return cached;

  const mapWidth = w + MAP_PAD * 2;
  const mapHeight = h + MAP_PAD * 2;
  const canvas = document.createElement('canvas');
  canvas.width = mapWidth;
  canvas.height = mapHeight;
  const context = canvas.getContext('2d');
  if (!context) return null;

  const pixels = context.createImageData(mapWidth, mapHeight);
  const data = pixels.data;
  const sdf = (x: number, y: number) => {
    const qx = Math.abs(x - (MAP_PAD + w / 2)) - (w / 2 - r);
    const qy = Math.abs(y - (MAP_PAD + h / 2)) - (h / 2 - r);
    const ox = Math.max(qx, 0);
    const oy = Math.max(qy, 0);
    return Math.hypot(ox, oy) + Math.min(Math.max(qx, qy), 0) - r;
  };

  for (let y = 0; y < mapHeight; y += 1) {
    for (let x = 0; x < mapWidth; x += 1) {
      const distance = sdf(x + 0.5, y + 0.5);
      const dx = sdf(x + 1.5, y + 0.5) - sdf(x - 0.5, y + 0.5);
      const dy = sdf(x + 0.5, y + 1.5) - sdf(x + 0.5, y - 0.5);
      const magnitude = Math.hypot(dx, dy) || 1;
      const nx = dx / magnitude;
      const ny = dy / magnitude;
      const innerDistance = Math.max(0, -distance);
      let strength = clamp(1 - innerDistance / EDGE_DEPTH, 0, 1);
      strength = strength * strength * (3 - 2 * strength);
      // A very small asymmetric bias makes the upper/right edge feel thicker than a flat blur.
      const bias = clamp(1 + (nx * 0.13) - (ny * 0.06), 0.78, 1.16);
      const amount = strength * bias * 118;
      const index = (y * mapWidth + x) * 4;
      data[index] = clamp(Math.round(127.5 + nx * amount), 0, 255);
      data[index + 1] = clamp(Math.round(127.5 + ny * amount), 0, 255);
      // Blue encodes a restrained specular mask, biased toward the upper-left rim.
      const rimLight = strength * clamp(0.42 - nx * 0.22 - ny * 0.36, 0.08, 0.92);
      data[index + 2] = clamp(Math.round(128 + rimLight * 127), 0, 255);
      data[index + 3] = 255;
    }
  }

  context.putImageData(pixels, 0, 0);
  const encoded = canvas.toDataURL('image/png');
  if (displacementCache.size > 160) displacementCache.delete(displacementCache.keys().next().value as string);
  displacementCache.set(key, encoded);
  return encoded;
}

function sanitizeClone(source: HTMLElement): HTMLElement {
  const clone = source.cloneNode(true) as HTMLElement;
  clone.removeAttribute('id');
  clone.removeAttribute('tabindex');
  clone.classList.add('cc-liquid-optics-scene');
  clone.setAttribute('aria-hidden', 'true');
  clone.setAttribute('inert', '');
  clone.style.pointerEvents = 'none';
  clone.style.position = 'absolute';
  clone.style.left = '0';
  clone.style.top = '0';
  clone.style.margin = '0';
  clone.style.maxWidth = 'none';
  clone.style.transform = 'none';
  clone.querySelectorAll('[id]').forEach(element => element.removeAttribute('id'));
  clone.querySelectorAll<HTMLElement>('a,button,input,select,textarea,[tabindex]').forEach(element => {
    element.tabIndex = -1;
    if ('disabled' in element) (element as HTMLButtonElement).disabled = true;
  });
  return clone;
}

/**
 * A browser-side Liquid Glass lens for the app's functional chrome.
 * It distorts a non-interactive live clone of the content behind the pane,
 * then layers a restrained tint and a moving specular reflection over it.
 */
export default function LiquidGlassOptics({ targetRef, sceneRef, mode }: LiquidGlassOpticsProps) {
  const generatedId = useId().replace(/[^a-zA-Z0-9_-]/g, '');
  const hostRef = useRef<HTMLDivElement | null>(null);
  const refractionRef = useRef<HTMLDivElement | null>(null);
  const cloneWrapRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const cloneRef = useRef<HTMLElement | null>(null);
  const paintVersion = useRef(0);

  useEffect(() => {
    const target = targetRef.current;
    const scene = sceneRef.current;
    const host = hostRef.current;
    const refraction = refractionRef.current;
    const cloneWrap = cloneWrapRef.current;
    const svg = svgRef.current;
    if (!target || !scene || !host || !refraction || !cloneWrap || !svg) return;

    let frame = 0;
    let cloneMarkup = '';
    let lastWidth = 0;
    let lastHeight = 0;
    let lastRadius = 0;

    const rebuildClone = () => {
      const nextClone = sanitizeClone(scene);
      const bounds = scene.getBoundingClientRect();
      nextClone.style.width = `${bounds.width}px`;
      nextClone.style.height = `${bounds.height}px`;
      nextClone.scrollTop = scene.scrollTop;
      nextClone.scrollLeft = scene.scrollLeft;
      cloneWrap.replaceChildren(nextClone);
      cloneRef.current = nextClone;
      cloneMarkup = scene.innerHTML;
    };

    const repaint = (forceClone = false) => {
      const targetBounds = target.getBoundingClientRect();
      const sceneBounds = scene.getBoundingClientRect();
      const width = Math.max(1, targetBounds.width);
      const height = Math.max(1, targetBounds.height);
      const computed = window.getComputedStyle(target);
      const radius = Number.parseFloat(computed.borderTopLeftRadius) || (mode === 'sidebar' ? 22 : 18);
      const changedSize = Math.abs(width - lastWidth) > 1 || Math.abs(height - lastHeight) > 1 || Math.abs(radius - lastRadius) > 1;

      if (forceClone || changedSize || !cloneRef.current || cloneMarkup !== scene.innerHTML) rebuildClone();
      const clone = cloneRef.current;
      if (clone) {
        clone.style.width = `${sceneBounds.width}px`;
        clone.style.height = `${sceneBounds.height}px`;
        clone.scrollTop = scene.scrollTop;
        clone.scrollLeft = scene.scrollLeft;
      }

      const mapUrl = createLensMap(width, height, radius);
      if (!mapUrl) return;
      const mapWidth = Math.ceil(width) + MAP_PAD * 2;
      const mapHeight = Math.ceil(height) + MAP_PAD * 2;
      const filterId = `cc-liquid-lens-${generatedId}-${++paintVersion.current}`;
      svg.innerHTML = `<defs><filter id="${filterId}" x="0" y="0" width="${mapWidth}" height="${mapHeight}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feImage href="${mapUrl}" xlink:href="${mapUrl}" x="0" y="0" width="${mapWidth}" height="${mapHeight}" preserveAspectRatio="none" result="lensMap"/><feFlood floodColor="rgb(128,128,128)" floodOpacity="1" result="neutralMap"/><feComposite in="lensMap" in2="neutralMap" operator="over" result="stableMap"/><feDisplacementMap in="SourceGraphic" in2="stableMap" scale="${REFRACTION_SCALE + 1.35}" xChannelSelector="R" yChannelSelector="G" result="redPass"/><feColorMatrix in="redPass" type="matrix" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="redOnly"/><feDisplacementMap in="SourceGraphic" in2="stableMap" scale="${REFRACTION_SCALE + 0.12}" xChannelSelector="R" yChannelSelector="G" result="greenPass"/><feColorMatrix in="greenPass" type="matrix" values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result="greenOnly"/><feDisplacementMap in="SourceGraphic" in2="stableMap" scale="${REFRACTION_SCALE - 1.1}" xChannelSelector="R" yChannelSelector="G" result="bluePass"/><feColorMatrix in="bluePass" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result="blueOnly"/><feComposite in="redOnly" in2="greenOnly" operator="arithmetic" k1="0" k2="1" k3="1" k4="0" result="redGreen"/><feComposite in="redGreen" in2="blueOnly" operator="arithmetic" k1="0" k2="1" k3="1" k4="0" result="refracted"/><feColorMatrix in="stableMap" type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 2 0 -1" result="rimSpecular"/><feBlend in="refracted" in2="rimSpecular" mode="screen"/></filter></defs>`;
      refraction.style.width = `${mapWidth}px`;
      refraction.style.height = `${mapHeight}px`;
      refraction.style.filter = `url(#${filterId})`;
      refraction.style.clipPath = `inset(${MAP_PAD}px round ${radius}px)`;
      // Align the sampled page with the actual point behind the glass surface.
      // The previous fixed MAP_PAD offset made the lens show the scene origin
      // instead of the pixels currently passing underneath the floating toolbar.
      cloneWrap.style.left = `${MAP_PAD + sceneBounds.left - targetBounds.left}px`;
      cloneWrap.style.top = `${MAP_PAD + sceneBounds.top - targetBounds.top}px`;
      cloneWrap.style.width = `${sceneBounds.width}px`;
      cloneWrap.style.height = `${sceneBounds.height}px`;
      host.style.setProperty('--cc-glass-radius', `${radius}px`);
      lastWidth = width;
      lastHeight = height;
      lastRadius = radius;
    };

    const schedule = (forceClone = false) => {
      if (frame) cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        frame = 0;
        repaint(forceClone);
      });
    };

    const onScroll = () => {
      if (cloneRef.current) {
        cloneRef.current.scrollTop = scene.scrollTop;
        cloneRef.current.scrollLeft = scene.scrollLeft;
      }
    };
    const onPointerMove = (event: PointerEvent) => {
      const bounds = target.getBoundingClientRect();
      host.style.setProperty('--cc-glass-x', `${((event.clientX - bounds.left) / Math.max(1, bounds.width)) * 100}%`);
      host.style.setProperty('--cc-glass-y', `${((event.clientY - bounds.top) / Math.max(1, bounds.height)) * 100}%`);
    };
    const onPointerLeave = () => {
      host.style.setProperty('--cc-glass-x', '22%');
      host.style.setProperty('--cc-glass-y', '0%');
    };
    const onResize = () => schedule(true);

    const mutations = new MutationObserver(() => schedule(true));
    mutations.observe(scene, { childList: true, subtree: true, characterData: true });
    const sizes = new ResizeObserver(() => schedule(true));
    sizes.observe(target);
    sizes.observe(scene);
    scene.addEventListener('scroll', onScroll, { passive: true });
    target.addEventListener('pointermove', onPointerMove, { passive: true });
    target.addEventListener('pointerleave', onPointerLeave, { passive: true });
    window.addEventListener('resize', onResize, { passive: true });
    repaint(true);

    return () => {
      if (frame) cancelAnimationFrame(frame);
      mutations.disconnect();
      sizes.disconnect();
      scene.removeEventListener('scroll', onScroll);
      target.removeEventListener('pointermove', onPointerMove);
      target.removeEventListener('pointerleave', onPointerLeave);
      window.removeEventListener('resize', onResize);
      cloneRef.current = null;
    };
  }, [targetRef, sceneRef, mode, generatedId]);

  return (
    <div ref={hostRef} className={`cc-liquid-optics cc-liquid-optics--${mode}`} aria-hidden="true">
      <div ref={refractionRef} className="cc-liquid-optics__refraction">
        <div ref={cloneWrapRef} className="cc-liquid-optics__clone" />
      </div>
      <div className="cc-liquid-optics__body" />
      <div className="cc-liquid-optics__specular" />
      <div className="cc-liquid-optics__rim" />
      <svg ref={svgRef} width="0" height="0" xmlnsXlink="http://www.w3.org/1999/xlink" className="cc-liquid-optics__filters" />
    </div>
  );
}
