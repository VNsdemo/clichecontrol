import { motion } from 'motion/react';

const items = [
  { id: 1, title: 'Placa #1204 cadastrada', meta: 'ha 2 min', cls: '' },
  { id: 2, title: 'Movimento #1042 registrado', meta: 'ha 15 min', cls: 'info' },
  { id: 3, title: 'Revisao #58 aprovada', meta: 'ha 42 min', cls: 'warn' },
  { id: 4, title: 'Backup automatico concluido', meta: 'ha 1 h', cls: '' },
  { id: 5, title: 'Sincronizacao DBFTP: 142 itens', meta: 'ha 2 h', cls: 'info' },
];

export function Activity() {
  return (
    <div className="panel">
      <div className="panel-head">
        <div className="panel-title">Atividade recente</div>
        <div className="panel-meta">ao vivo</div>
      </div>
      <div className="activity">
        {items.map((it, i) => (
          <motion.div
            key={it.id}
            className="act"
            initial={{ opacity: 0, x: -6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 + i * 0.06, duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
          >
            <span className={`act-bullet ${it.cls}`} />
            <div className="act-body">
              <strong>{it.title}</strong>
              <span>{it.meta}</span>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}