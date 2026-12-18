import { motion } from 'motion/react';

export function Ring({ size = 44, stroke = 3, pct = 0, color }: { size?: number; stroke?: number; pct?: number; color?: string }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <svg className="ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <circle className="ring-bg" cx={size / 2} cy={size / 2} r={r} />
      <motion.circle
        className="ring-fill"
        cx={size / 2}
        cy={size / 2}
        r={r}
        strokeDasharray={c}
        initial={{ strokeDashoffset: c }}
        animate={{ strokeDashoffset: c * (1 - pct / 100) }}
        transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1] }}
        style={color ? { stroke: color } : undefined}
      />
    </svg>
  );
}