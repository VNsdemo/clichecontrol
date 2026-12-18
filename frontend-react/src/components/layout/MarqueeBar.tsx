import { motion } from 'motion/react';

const items = [
  'Sistema online',
  'Prensa 01 operacional',
  'Backup 08:41 OK',
  '5 usuarios conectados',
  'Versao 4.0.0',
  'Turno A em producao',
  'Sincronizacao DBFTP ativa',
];

export function MarqueeBar() {
  return (
    <div className="marquee-bar">
      <div className="marquee">
        <motion.div
          className="marquee-track"
          animate={{ x: ['0%', '-50%'] }}
          transition={{ duration: 40, repeat: Infinity, ease: 'linear' }}
        >
          {items.map((it, i) => (
            <span key={i} className="marquee-item">{it}</span>
          ))}
          {items.map((it, i) => (
            <span key={`dup-${i}`} className="marquee-item">{it}</span>
          ))}
        </motion.div>
      </div>
    </div>
  );
}