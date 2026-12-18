import { useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';

const nav = [
  { id: 'dashboard', icon: '>', label: 'Painel' },
  { id: 'catalog', icon: '#', label: 'Catalogo' },
  { id: 'movements', icon: '~', label: 'Movimentos' },
  { id: 'reviews', icon: '!', label: 'Revisoes' },
  { id: 'settings', icon: '*', label: 'Config' },
];

export function Sidebar() {
  const [active, setActive] = useState('dashboard');
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">CC</div>
        <span className="brand-name">Cliche Control</span>
      </div>
      <nav className="sidebar-nav">
        {nav.map((item) => (
          <button
            key={item.id}
            className={`nav-item${active === item.id ? ' active' : ''}`}
            onClick={() => setActive(item.id)}
          >
            <AnimatePresence>
              {active === item.id && (
                <motion.span
                  key="ind"
                  className="nav-indicator"
                  layoutId="nav-indicator"
                  transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                />
              )}
            </AnimatePresence>
            <span className="nav-icon">{item.icon}</span>
            <span className="nav-label">{item.label}</span>
          </button>
        ))}
      </nav>
      <div className="sidebar-foot">
        <span className="live-dot" />
        <span>Online</span>
      </div>
    </aside>
  );
}