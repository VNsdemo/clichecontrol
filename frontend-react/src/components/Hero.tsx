import { useCountUp } from '../hooks/useCountUp';
import { Sparkline } from './Sparkline';

const sparkData = [42, 58, 51, 67, 74, 62, 71, 88, 79, 92, 85, 96];

export function Hero({ value }: { value: number }) {
  const count = useCountUp(value, 1800);
  return (
    <section className="hero">
      <div className="hero-label">Producao · ultimas 24h</div>
      <div className="hero-main">
        <div>
          <div className="hero-value">
            {count.toLocaleString('pt-BR')}
            <span className="hero-value-unit">placas</span>
          </div>
          <p className="hero-sub">
            Total processado nas ultimas 24 horas. Contador atualizado em tempo real conforme novos registros entram no sistema.
          </p>
        </div>
        <div className="hero-chart">
          <Sparkline data={sparkData} />
        </div>
      </div>
      <div className="hero-meta">
        <div className="hero-meta-item">
          <span>vs. ontem</span>
          <strong className="pos">+12.4%</strong>
        </div>
        <div className="hero-meta-item">
          <span>meta diaria</span>
          <strong>2.000</strong>
        </div>
        <div className="hero-meta-item">
          <span>pico</span>
          <strong>168/h</strong>
        </div>
        <div className="hero-meta-item">
          <span>tendencia</span>
          <strong className="pos">alta</strong>
        </div>
      </div>
    </section>
  );
}