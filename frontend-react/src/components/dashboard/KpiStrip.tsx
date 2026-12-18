import { motion } from 'motion/react';
import { SplitFlap } from '../ui/SplitFlap';
import { TiltCard } from '../ui/TiltCard';

type Data = { production: number; movements: number; reviews: number };

export function KpiStrip({ data }: { data: Data }) {
  return (
    <section className="kpi-strip">
      <TiltCard className="kpi-card">
        <div className="kpi-head">
          <span>Placas ativas</span>
          <span className="kpi-trend">+12%</span>
        </div>
        <div className="kpi-value-wrap">
          <SplitFlap value={data.production} digits={5} size="md" />
        </div>
        <div className="kpi-meter">
          <div className="kpi-meter-track">
            <motion.div
              className="kpi-meter-fill"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 0.62 }}
              transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1], delay: 0.2 }}
            />
          </div>
          <span>62%</span>
        </div>
      </TiltCard>

      <TiltCard className="kpi-card">
        <div className="kpi-head">
          <span>Movimentos hoje</span>
          <span className="kpi-trend">+8%</span>
        </div>
        <div className="kpi-value-wrap">
          <SplitFlap value={data.movements} digits={3} size="md" />
        </div>
        <div className="kpi-meter">
          <div className="kpi-meter-track">
            <motion.div
              className="kpi-meter-fill cyan"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 0.88 }}
              transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1], delay: 0.35 }}
            />
          </div>
          <span>88%</span>
        </div>
      </TiltCard>

      <TiltCard className="kpi-card">
        <div className="kpi-head">
          <span>Revisoes pendentes</span>
          <span className="kpi-trend neg">-3</span>
        </div>
        <div className="kpi-value-wrap">
          <SplitFlap value={data.reviews} digits={2} size="md" />
        </div>
        <div className="kpi-meter">
          <div className="kpi-meter-track">
            <motion.div
              className="kpi-meter-fill"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 0.22 }}
              transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1], delay: 0.5 }}
            />
          </div>
          <span>22%</span>
        </div>
      </TiltCard>
    </section>
  );
}