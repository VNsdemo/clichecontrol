import { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';

const commands = [
  { id: 'dashboard', label: 'Ir para Painel', icon: '>', key: '1' },
  { id: 'catalog', label: 'Abrir Catalogo', icon: '#', key: '2' },
  { id: 'movements', label: 'Registrar Movimento', icon: '~', key: '3' },
  { id: 'reviews', label: 'Revisoes Pendentes', icon: '!', key: '4' },
  { id: 'settings', label: 'Configuracoes', icon: '*', key: '5' },
  { id: 'backup', label: 'Forcar Backup', icon: '@', key: 'B' },
  { id: 'export', label: 'Exportar Relatorio', icon: '%', key: 'E' },
];

export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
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
      if (e.key === 'Enter') { e.preventDefault(); onClose(); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, filtered.length, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="command-backdrop"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.15 }}
          onClick={onClose}
        >
          <motion.div
            className="command-palette"
            initial={{ opacity: 0, y: 16, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 10, scale: 0.97 }}
            transition={{ type: 'spring', stiffness: 420, damping: 32 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="command-input-wrap">
              <span className="command-input-marker">CMD</span>
              <input
                autoFocus
                value={query}
                onChange={(e) => { setQuery(e.target.value); setIndex(0); }}
                placeholder="Buscar comando ou tela..."
              />
            </div>
            <div className="command-results">
              {filtered.map((c, i) => (
                <button
                  key={c.id}
                  className={`command-item${i === index ? ' active' : ''}`}
                  onMouseEnter={() => setIndex(i)}
                  onClick={onClose}
                >
                  <span className="command-item-icon">{c.icon}</span>
                  <span>{c.label}</span>
                  <span className="command-item-key">{c.key}</span>
                </button>
              ))}
              {filtered.length === 0 && <div className="command-empty">Nenhum comando encontrado</div>}
            </div>
            <div className="command-footer">
              <span><kbd>↑</kbd> <kbd>↓</kbd> navegar</span>
              <span><kbd>enter</kbd> abrir</span>
              <span><kbd>esc</kbd> fechar</span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}