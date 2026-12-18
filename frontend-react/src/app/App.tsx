import { useEffect, useState } from 'react';
import { FlowSchematic, Measurement, Plate, TitleBlock, CoordReadout } from '../components/Blueprint';
import { CommandPalette } from '../components/CommandPalette';

const legendGroups = [
  {
    label: 'ELEMENTOS',
    items: [
      { id: 'dashboard', sym: '◆', symCls: 'accent', label: 'PAINEL' },
      { id: 'catalog', sym: '○', symCls: 'c', label: 'PLACAS' },
      { id: 'movements', sym: '◇', symCls: 'm', label: 'MOVIMENTOS' },
      { id: 'reviews', sym: '▲', symCls: 'y', label: 'REVISOES' },
    ],
  },
  {
    label: 'SISTEMA',
    items: [
      { id: 'audit', sym: '■', symCls: 'k', label: 'AUDITORIA' },
      { id: 'settings', sym: '◉', symCls: 'accent', label: 'CONFIG' },
    ],
  },
];

const pageTitles: Record<string, string> = {
  dashboard: 'PAINEL',
  catalog: 'PLACAS',
  movements: 'MOVIMENTOS',
  reviews: 'REVISOES',
  audit: 'AUDITORIA',
  settings: 'CONFIGURACOES',
};

export default function App() {
  const [active, setActive] = useState('dashboard');
  const [cmdOpen, setCmdOpen] = useState(false);
  const [plates, setPlates] = useState(1248);
  const [movements, setMovements] = useState(86);
  const [reviews, setReviews] = useState(14);
  const [archive, setArchive] = useState(3204);

  useEffect(() => {
    const id = setInterval(() => {
      setPlates((p) => p + 1 + Math.floor(Math.random() * 3));
      if (Math.random() > 0.5) setMovements((m) => m + 1);
      if (Math.random() > 0.8) setReviews((r) => Math.max(0, r + (Math.random() > 0.6 ? 1 : -1)));
      setArchive((a) => a + 1 + Math.floor(Math.random() * 2));
    }, 3800);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <div className="app">
      {/* TOP BAR */}
      <div className="topbar">
        <div className="topbar-left">
          <b>PP PRINT</b>
          <span>/</span>
          <span>{pageTitles[active]}</span>
        </div>
        <div className="topbar-right">
          <button className="stamp" onClick={() => setCmdOpen(true)}>
            ⌘K BUSCAR
          </button>
          <span className="stamp live">SISTEMA ONLINE</span>
        </div>
      </div>

      {/* SHEET */}
      <div className="sheet">
        <div className="reg-mark tl" />
        <div className="reg-mark tr" />
        <div className="reg-mark bl" />
        <div className="reg-mark br" />

        <div className="main">
          {/* LEGEND */}
          <aside className="legend">
            <div className="legend-head">LEGENDA · REV 4.0</div>
            {legendGroups.map((g) => (
              <div key={g.label} className="legend-group">
                <div className="legend-group-label">{g.label}</div>
                {g.items.map((it) => (
                  <button
                    key={it.id}
                    className={`legend-item${active === it.id ? ' active' : ''}`}
                    onClick={() => setActive(it.id)}
                  >
                    <span className={`legend-sym ${it.symCls}`}>{it.sym}</span>
                    <span>{it.label}</span>
                  </button>
                ))}
              </div>
            ))}
            <div className="legend-footer">
              <div>PP PRINT · CLICHE CONTROL</div>
              <div>REV 4.0.0 · 18·12·2026</div>
            </div>
          </aside>

          {/* WORKSPACE */}
          <div className="workspace">
            {active === 'dashboard' && (
              <>
                <div className="section">
                  <div className="section-head">
                    <div className="section-head-title">FLUXO DE PRODUCAO</div>
                    <div className="section-head-meta">ESC 1:1 · UNID MM</div>
                  </div>
                  <div className="schematic">
                    <FlowSchematic
                      plates={plates}
                      movements={movements}
                      reviews={reviews}
                      archive={archive}
                    />
                  </div>
                </div>

                <div className="section">
                  <div className="section-head">
                    <div className="section-head-title">MEDICOES</div>
                    <div className="section-head-meta">TURNO A</div>
                  </div>
                  <div className="measures">
                    <Measurement label="PLACAS ATIVAS" value={plates} delta="+12% vs ontem" />
                    <Measurement label="MOVIMENTOS HOJE" value={movements} delta="+8% vs ontem" />
                    <Measurement label="REVISOES PENDENTES" value={reviews} delta="-3 esta hora" neg />
                    <Measurement label="ARQUIVO TOTAL" value={archive} delta="+18 esta hora" />
                  </div>
                </div>

                <div className="section">
                  <div className="section-head">
                    <div className="section-head-title">PLACAS CMYK</div>
                    <div className="section-head-meta">4 CORES · 120×85CM</div>
                  </div>
                  <div className="plates">
                    <Plate color="c" code="PL-1204-C" meta="CIANO · ATIVA" />
                    <Plate color="m" code="PL-1204-M" meta="MAGENTA · ATIVA" />
                    <Plate color="y" code="PL-1204-Y" meta="AMARELO · ATIVA" />
                    <Plate color="k" code="PL-1204-K" meta="PRETO · ATIVA" />
                  </div>
                </div>
              </>
            )}

            {active !== 'dashboard' && (
              <div className="section">
                <div className="section-head">
                  <div className="section-head-title">{pageTitles[active]}</div>
                  <div className="section-head-meta">EM CONSTRUCAO</div>
                </div>
                <div style={{ padding: 60, textAlign: 'center', border: '1px dashed var(--line-strong)', fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--ink-3)', letterSpacing: '0.1em' }}>
                  MODULO "{pageTitles[active]}" SERA PORTADO NA PROXIMA FASE
                </div>
              </div>
            )}

            <TitleBlock />
          </div>
        </div>
      </div>

      {/* BOTTOM BAR */}
      <div className="botbar">
        <CoordReadout />
        <div className="scale">
          <span>ESCALA 1:1</span>
          <span className="scale-bar" />
          <span>100MM</span>
        </div>
        <div>PP PRINT · CLICHE CONTROL · v4.0.0</div>
      </div>

      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        onNavigate={setActive}
      />
    </div>
  );
}