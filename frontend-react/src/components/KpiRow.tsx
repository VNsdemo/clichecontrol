import { motion } from 'motion/react';
import { useCountUp } from '../hooks/useCountUp';
import { Ring } from './Ring';

type Kpi = {
  label: string;
  value: number;
  pct: number;
  trend?: string;
  trendNeg?: boolean;
};

const kpis: Kpi[] = [
  { label: 'Placas ativas', value: 1248, pct: 62, trend: '+12%' },
  { label: 'Movimentos hoje', value: 86, pct: 88, trend: '+8%' },
  { label: 'Revisoes', value: 14, pct: 22, trend: '-3', trendNeg: true },
  { label: 'Prensas ativas', value: 3, pct: 100, trend: 'estavel' },
];

function KpiCard({ kpi, delay }: { kpi: Kpi; delay: number }) {
  const count = useCountUp(kpi.value, 1400, delay);
  return (
    <motion.div
      className="kpi"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: delay / 1000, ease: [0.16, 1, 0.3, 1] }}
    >
      <div className="kpi-body">
        <div className="kpi-label">{kpi.label}</div>
        <div className="kpi-value">{count.toLocaleString('pt-BR')}</div>
        {kpi.trend && (
          <div className={`kpi-trend${kpi.trendNeg ? ' neg' : ''}`}>
            {kpi.trend.startsWith('+') || kpi.trend.startsWith('-') ? <span className="arrow">{kpi.trend.startsWith('+') ? '↑' : '↓'}</span> : null}
            {kpi.trend.replace(/^[+-]/, '')}
          </div>
        )}
      </div>
      <Ring pct={kpi.pct} />
    </motion.div>
  );
}

export function KpiRow() {
  return (
    <section className="kpi-row">
      {kpis.map((k, i) => (
        <KpiCard key={k.label} kpi={k} delay={i * 80} />
      ))}
    </section>
  );
}