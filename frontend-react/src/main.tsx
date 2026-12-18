import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './app/App.tsx';
import ErrorBoundary from './components/feedback/ErrorBoundary.tsx';
import './styles.css';
import './styles/blueprint-operational.css';
import './styles/theme-tokens.css';
import './styles/motion.css';
import './styles/experience-3.css';
import './styles/visual-direction-3.css';
import './styles/liquid-glass-optics.css';
import './styles/liquid-minimal.css'; // Preserve the current React experience when ?ui=fresh is absent.
import './styles/clean-liquid.css';
import './styles/liquid-glass-modes.css';

// The new interface runs side-by-side with the current workspace until approved.
const interfaceMode = new URLSearchParams(window.location.search).get('ui');
if (interfaceMode === 'fresh') document.documentElement.dataset.interface = 'fresh';
else delete document.documentElement.dataset.interface;

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>,
);
