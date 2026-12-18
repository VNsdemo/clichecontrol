import { useState } from 'react';
import { motion } from 'motion/react';

const initial = [
  { id: 1, label: 'Revisar lote de placas #221', meta: 'urgente', done: false },
  { id: 2, label: 'Aprovar movimentos pendentes', meta: 'hoje', done: false },
  { id: 3, label: 'Atualizar catalogo de cliches', meta: 'amanha', done: true },
  { id: 4, label: 'Conferir sincronizacao DBFTP', meta: 'hoje', done: false },
];

export function Tasks() {
  const [tasks, setTasks] = useState(initial);
  const toggle = (id: number) => setTasks(ts => ts.map(t => t.id === id ? { ...t, done: !t.done } : t));

  return (
    <div className="panel">
      <div className="panel-head">
        <div className="panel-title">Tarefas pendentes</div>
        <div className="panel-meta">{tasks.filter(t => !t.done).length} abertas</div>
      </div>
      <div className="tasks">
        {tasks.map((t, i) => (
          <motion.button
            key={t.id}
            className={`task${t.done ? ' done' : ''}`}
            onClick={() => toggle(t.id)}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 + i * 0.05, duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            whileTap={{ scale: 0.99 }}
          >
            <div className="task-check">
              <svg width="10" height="10" viewBox="0 0 12 12">
                <path d="M2.5 6.5L5 9L9.5 4" stroke="var(--bg)" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
            <div className="task-body">{t.label}</div>
            <div className="task-meta">{t.meta}</div>
          </motion.button>
        ))}
      </div>
    </div>
  );
}