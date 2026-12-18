import { useEffect, useState } from 'react';
import { motion } from 'motion/react';

type Line = { id: number; time: string; msg: string; cls?: 'ok' | 'warn' };

const pool: Array<{ msg: string; cls?: 'ok' | 'warn' }> = [
  { msg: 'backup automatico concluido', cls: 'ok' },
  { msg: '3 movimentos processados' },
  { msg: 'placa #1204 cadastrada', cls: 'ok' },
  { msg: 'sync DBFTP: 142 registros' },
  { msg: 'revisao pendente atribuida', cls: 'warn' },
  { msg: 'catalogo atualizado' },
  { msg: 'sessao renovada' },
  { msg: 'indice reconstruido', cls: 'ok' },
];

function now() {
  const d = new Date();
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`;
}

export function Terminal() {
  const [lines, setLines] = useState<Line[]>(() => [
    { id: 1, time: now(), msg: 'sistema inicializado', cls: 'ok' },
    { id: 2, time: now(), msg: 'agendador de backups ativo' },
    { id: 3, time: now(), msg: 'prensa 01 conectada', cls: 'ok' },
  ]);
  const [nextId, setNextId] = useState(4);

  useEffect(() => {
    const id = setInterval(() => {
      setLines((prev) => {
        const pick = pool[Math.floor(Math.random() * pool.length)];
        const next: Line = { id: nextId, time: now(), msg: pick.msg, cls: pick.cls };
        const merged = [...prev, next];
        return merged.length > 8 ? merged.slice(-8) : merged;
      });
      setNextId((n) => n + 1);
    }, 2800);
    return () => clearInterval(id);
  }, [nextId]);

  return (
    <div className="terminal">
      <div className="terminal-head">
        <div className="terminal-dots"><span /><span /><span /></div>
        <span>log de operacao</span>
        <span style={{ marginLeft: 'auto', color: 'var(--accent)' }}>ao vivo</span>
      </div>
      <div className="terminal-body">
        {lines.map((l) => (
          <motion.div
            key={l.id}
            className="terminal-line"
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.2 }}
          >
            <span className="terminal-time">{l.time}</span>
            <span className={`terminal-msg ${l.cls || ''}`}>{l.msg}</span>
          </motion.div>
        ))}
        <div className="terminal-line">
          <span className="terminal-time">{now()}</span>
          <span className="terminal-cursor">_</span>
        </div>
      </div>
    </div>
  );
}