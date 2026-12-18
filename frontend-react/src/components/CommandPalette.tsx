import { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';

const commands = [
  { id: 'dashboard', label: 'IR PARA PAINEL', key: '1' },
  { id: 'catalog', label: 'ABRIR CATALOGO', key: '2' },
  { id: 'movements', label: 'REGISTRAR MOVIMENTO', key: '3' },
  { id: 'reviews', label: 'REVISOES PENDENTES', key: '4' },
  { id: 'audit', label: 'AUDITORIA', key: '5' },
  { id: 'settings', label: 'CONFIGURACOES', key: ',' },
];

export function CommandPalette({
  open,
  onClose,
  onNavigate,
}: {
  open: boolean;
  onClose: () => void;
  onNavigate: (id: string) => void;
}) {
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const filtered = useMemo(
    () => commands.filter((c) => c.label.toLowerCase().includes(query.toLowerCase())),
    [query],
  );

  useEffect(() => {
    if (!open) { setQuery(''); setIndex(0); return; }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'ArrowDown') { e.preventDefault(); setIndex((i) => Math.min(filtered.length - 1, i + 1)); }
      if (e.key === 'ArrowUp') { e.preventDefault(); setIndex((i) => Math.max(0, i - 1)); }
      if (e.key === 'Enter') {
        e.preventDefault();
        const c = filtered[index];
        if (c) onNavigate(c.id);
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, filtered, index, onClose, onNavigate]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="cmd-backdrop"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.12 }}
          onClick={onClose}
        >
          <motion.div
            className="cmd-palette"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 6 }}
            transition={{ duration: 0.15, ease: [0.16, 1, 0.3, 1] }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="cmd-input-wrap">
              <input
                autoFocus
                value={query}
                onChange={(e) => { setQuery(e.target.value); setIndex(0); }}
                placeholder="BUSCAR COMANDO"
              />
            </div>
            <div className="cmd-results">
              {filtered.map((c, i) => (
                <button
                  key={c.id}
                  className={`cmd-item${i === index ? ' active' : ''}`}
                  onMouseEnter={() => setIndex(i)}
                  onClick={() => { onNavigate(c.id); onClose(); }}
                >
                  <span className="cmd-item-idx">{String(i + 1).padStart(2, '0')}</span>
                  <span>{c.label}</span>
                  <span className="cmd-item-key">{c.key}</span>
                </button>
              ))}
              {filtered.length === 0 && (
                <div style={{ padding: 24, textAlign: 'center', color: 'var(--ink-3)', fontFamily: 'var(--font-mono)', fontSize: 11 }}>
                  NENHUM COMANDO
                </div>
              )}
            </div>
            <div className="cmd-footer">
              <span>↑↓ NAVEGAR</span>
              <span>ENTER SELECIONAR</span>
              <span>ESC FECHAR</span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}