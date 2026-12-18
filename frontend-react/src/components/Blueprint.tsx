import { useEffect, useState } from 'react';
import { motion } from 'motion/react';
import { useCountUp } from '../hooks/useCountUp';

/* ═══ CoordReadout ═══ */
export function CoordReadout() {
  const [pos, setPos] = useState({ x: 0, y: 0 });
  useEffect(() => {
    const onMove = (e: MouseEvent) => setPos({ x: e.clientX, y: e.clientY });
    window.addEventListener('mousemove', onMove);
    return () => window.removeEventListener('mousemove', onMove);
  }, []);
  return (
    <div className="coords">
      <span><b>X</b> {String(pos.x).padStart(4, '0')}</span>
      <span><b>Y</b> {String(pos.y).padStart(4, '0')}</span>
    </div>
  );
}

/* ═══ TitleBlock ═══ */
export function TitleBlock() {
  return (
    <div className="titleblock">
      <div className="titleblock-title">PP PRINT / CLICHE CONTROL</div>
      <div className="titleblock-row"><span>REV</span><b>4.0.0</b></div>
      <div className="titleblock-row"><span>SHEET</span><b>01 / 01</b></div>
      <div className="titleblock-row"><span>SCALE</span><b>1:1</b></div>
      <div className="titleblock-row"><span>DATE</span><b>18·12·2026</b></div>
    </div>
  );
}

/* ═══ Flow Schematic ═══ */
type FlowProps = {
  plates: number;
  movements: number;
  reviews: number;
  archive: number;
};

export function FlowSchematic({ plates, movements, reviews, archive }: FlowProps) {
  const pc = useCountUp(plates, 1400);
  const mc = useCountUp(movements, 1400, 100);
  const rc = useCountUp(reviews, 1400, 200);
  const ac = useCountUp(archive, 1400, 300);

  const nodes = [
    { x: 60, y: 82, w: 110, h: 56, label: 'PRENSA 01', value: 'ON', sub: 'ok' },
    { x: 60, y: 262, w: 110, h: 56, label: 'PRENSA 02', value: 'ON', sub: 'ok' },
    { x: 260, y: 172, w: 120, h: 60, label: 'PLACAS', value: pc.toLocaleString('pt-BR'), sub: 'ativas' },
    { x: 460, y: 172, w: 140, h: 60, label: 'MOVIMENTOS', value: mc.toLocaleString('pt-BR'), sub: 'hoje' },
    { x: 680, y: 172, w: 120, h: 60, label: 'REVISOES', value: rc.toLocaleString('pt-BR'), sub: 'pendentes' },
    { x: 850, y: 172, w: 120, h: 60, label: 'ARQUIVO', value: ac.toLocaleString('pt-BR'), sub: 'total' },
  ];

  const edges = [
    'M 170,110 L 215,110 L 215,196 L 260,196',
    'M 170,290 L 215,290 L 215,208 L 260,208',
    'M 380,202 L 460,202',
    'M 600,202 L 680,202',
    'M 800,202 L 850,202',
  ];

  return (
    <svg className="schematic-svg" viewBox="0 0 1000 400" preserveAspectRatio="xMidYMid meet">
      {/* Edges - base dim line */}
      {edges.map((d, i) => (
        <path key={`b-${i}`} d={d} stroke="var(--line-strong)" strokeWidth="1" fill="none" />
      ))}
      {/* Edges - flowing dash */}
      {edges.map((d, i) => (
        <motion.path
          key={`f-${i}`}
          d={d}
          stroke="var(--accent)"
          strokeWidth="1.5"
          strokeDasharray="3 12"
          fill="none"
          animate={{ strokeDashoffset: [0, -30] }}
          transition={{ duration: 1.2, repeat: Infinity, ease: 'linear', delay: i * 0.15 }}
        />
      ))}
      {/* Nodes */}
      {nodes.map((n, i) => (
        <motion.g
          key={n.label}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.08, duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
        >
          <rect x={n.x} y={n.y} width={n.w} height={n.h} fill="var(--bg)" stroke="var(--ink-3)" strokeWidth="1" />
          <rect x={n.x} y={n.y} width={n.w} height="14" fill="var(--ink-4)" />
          <text x={n.x + 8} y={n.y + 11} className="node-label">{n.label}</text>
          <text x={n.x + n.w / 2} y={n.y + 40} textAnchor="middle" className="node-value">{n.value}</text>
          <text x={n.x + n.w / 2} y={n.y + 54} textAnchor="middle" className="node-sub">{n.sub}</text>
          {/* Registration corner on each node */}
          <line x1={n.x} y1={n.y} x2={n.x + 8} y2={n.y} stroke="var(--accent)" strokeWidth="1.5" />
          <line x1={n.x} y1={n.y} x2={n.x} y2={n.y + 8} stroke="var(--accent)" strokeWidth="1.5" />
          <line x1={n.x + n.w} y1={n.y + n.h} x2={n.x + n.w - 8} y2={n.y + n.h} stroke="var(--accent)" strokeWidth="1.5" />
          <line x1={n.x + n.w} y1={n.y + n.h} x2={n.x + n.w} y2={n.y + n.h - 8} stroke="var(--accent)" strokeWidth="1.5" />
        </motion.g>
      ))}
    </svg>
  );
}

/* ═══ Measurement (KPI) ═══ */
export function Measurement({
  label,
  value,
  unit,
  delta,
  neg,
}: {
  label: string;
  value: number;
  unit?: string;
  delta?: string;
  neg?: boolean;
}) {
  const count = useCountUp(value, 1400);
  return (
    <div className="measure">
      <div className="measure-dim">
        <span className="measure-tick left" />
        <span className="measure-value">{count.toLocaleString('pt-BR')}{unit || ''}</span>
        <span className="measure-tick right" />
      </div>
      <div className="measure-label">{label}</div>
      {delta && (
        <div className={`measure-delta${neg ? ' neg' : ''}`}>{delta}</div>
      )}
    </div>
  );
}

/* ═══ Plate (CMYK tile) ═══ */
export function Plate({ color, code, meta }: { color: 'c' | 'm' | 'y' | 'k'; code: string; meta: string }) {
  return (
    <div className="plate">
      <div className={`plate-chip ${color}`} />
      <div className="plate-code">{code}</div>
      <div className="plate-meta">{meta}</div>
      <div className="plate-reg">◱</div>
    </div>
  );
}