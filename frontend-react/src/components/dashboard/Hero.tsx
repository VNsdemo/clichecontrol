import { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { SplitFlap } from '../ui/SplitFlap';

export function Hero({ production }: { production: number }) {
  const [delta, setDelta] = useState<number | null>(null);
  const prev = useRef(production);

  useEffect(() => {
    if (production !== prev.current) {
      setDelta(production - prev.current);
      prev.current = production;
      const id = setTimeout(() => setDelta(null), 1400);
      return () => clearTimeout(id);
    }
  }, [production]);

  return (
    <section className="hero">
      <div className="hero-marks" />
      <div className="hero-label">Producao hoje</div>
      <div className="hero-counter-wrap">
        <SplitFlap value={production} digits={5} size="lg" />
        <AnimatePresence>
          {delta !== null && (
            <motion.span
              key={`${production}-${delta}`}
              className="hero-delta"
              initial={{ opacity: 0, y: 0 }}
              animate={{ opacity: 1, y: -28 }}
              exit={{ opacity: 0, y: -48 }}
              transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
            >
              +{delta}
            </motion.span>
          )}
        </AnimatePresence>
      </div>
      <p className="hero-sub">
        Placas processadas nas ultimas 24h. Contador sincronizado em tempo real.
      </p>
      <div className="hero-meta">
        <div className="hero-meta-item">
          <span>vs ontem</span>
          <strong className="pos">+12.4%</strong>
        </div>
        <div className="hero-meta-item">
          <span>meta diaria</span>
          <strong>2.000</strong>
        </div>
        <div className="hero-meta-item">
          <span>ultima atualizacao</span>
          <strong>agora</strong>
        </div>
      </div>
    </section>
  );
}