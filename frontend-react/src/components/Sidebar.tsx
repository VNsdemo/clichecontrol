import { motion, LayoutGroup } from 'motion/react';

const groups = [
  { label: 'Operacao', items: [
    { id: 'dashboard', icon: '◊', label: 'Painel' },
    { id: 'catalog', icon: '▤', label: 'Catalogo', count: 1248 },
    { id: 'movements', icon: '⇄', label: 'Movimentos' },
  ]},
  { label: 'Qualidade', items: [
    { id: 'reviews', icon: '✓', label: 'Revisoes', count: 14 },
    { id: 'audit', icon: '◉', label: 'Auditoria' },
  ]},
  { label: 'Sistema', items: [
    { id: 'settings', icon: '⚙', label: 'Configuracoes' },
  ]},
];

export function Sidebar({ active, onNavigate }: { active: string; onNavigate: (id: string) => void }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">CC</div>
        <div>
          <div className="brand-name">Cliche Control</div>
          <div className="brand-sub">PP Print</div>
        </div>
      </div>

      <LayoutGroup>
        {groups.map((g) => (
          <div key={g.label} className="nav-group">
            <div className="nav-label">{g.label}</div>
            {g.items.map((it) => (
              <button
                key={it.id}
                className={`nav-item${active === it.id ? ' active' : ''}`}
                onClick={() => onNavigate(it.id)}
              >
                {active === it.id && (
                  <motion.div
                    layoutId="nav-bg"
                    style={{
                      position: 'absolute',
                      inset: 0,
                      background: 'var(--accent-soft)',
                      borderRadius: 6,
                      zIndex: -1,
                    }}
                    transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                  />
                )}
                <span className="nav-icon">{it.icon}</span>
                <span>{it.label}</span>
                {it.count !== undefined && <span className="nav-count">{it.count}</span>}
              </button>
            ))}
          </div>
        ))}
      </LayoutGroup>

      <div className="sidebar-foot">
        <span className="live-dot" />
        <span>Online</span>
      </div>
    </aside>
  );
}