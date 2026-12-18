import { motion } from 'motion/react';

const items = [
  { id: 1, title: 'Placa #1204 cadastrada', meta: 'ha 2 min', cls: '' },
  { id: 2, title: 'Movimento #1042 registrado', meta: 'ha 15 min', cls: 'info' },
  { id: 3, title: 'Revisao aprovada', meta: 'ha 1 h', cls: 'warn' },
  { id: 4, title: 'Backup automatico concluido', meta: 'ha 2 h', cls: '' },
  { id: 5, title: 'Usuario conectado: operador02', meta: 'ha 3 h', cls: 'info' },
];

export function Activity() {
  return (
    <div className="terminal">
      <div className="section-head">
        <span className="section-head-label">atividade recente</span>
        <span className="section-head-meta">5 eventos</span>
      </div>
      <div className="activity">
        {items.map((it, i) => (
          <motion.div
            key={it.id}
            className="activity-item"
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.15 + i * 0.07, type: 'spring', stiffness: 280, damping: 24 }}
          >
            <span className={`activity-bullet ${it.cls}`} />
            <div className="activity-body">
              <strong>{it.title}</strong>
              <span>{it.meta}</span>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}