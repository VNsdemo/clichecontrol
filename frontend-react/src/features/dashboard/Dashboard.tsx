import React, { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { fmtCode, fmtDate } from '../../services/api.ts';
import { Badge, Button, Loading, SearchBox } from '../../components/ui/index.tsx';
import { labelState } from '../../shared/index.ts';
import { useMotionExperience } from '../../motion/context.tsx';
import OperationalSchematic from './OperationalSchematic.tsx';

const COUNT = new Intl.NumberFormat('pt-BR');

const STATES = [
  ['received', 'Recebido'],
  ['stored', 'Guardado'],
  ['glued', 'Colado'],
  ['in_machine', 'Em máquina'],
  ['unglued', 'Descolado'],
  ['other', 'Outro'],
] as const;

export default function Dashboard({ apiCall, go, openItem }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const motionProfile = useMotionExperience();
  const animate = motionProfile.enabled && !motionProfile.reduced;

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError('');
    apiCall('/api/dashboard')
      .then(value => {
        if (!alive) return;
        setData(value);
        setUpdatedAt(new Date());
      })
      .catch(reason => { if (alive) setError(reason?.message || 'Não foi possível carregar o painel.'); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [apiCall, refreshKey]);

  const totals = data?.totals || {};
  const states = totals.item_states || {};
  const maxState = useMemo(() => Math.max(1, ...STATES.map(([key]) => Number(states[key] || 0))), [states]);

  if (!data && loading) return <div className="cld-loading"><span className="cld-loading-mark">CC</span><Loading label="Lendo o estoque atual" /></div>;
  if (!data && error) return <section className="cld-error" role="alert"><span>Não foi possível atualizar</span><h1>O painel não carregou.</h1><p>{error}</p><Button onClick={() => setRefreshKey(value => value + 1)}>Tentar novamente</Button></section>;

  const headline = [
    { id: 'items', label: 'Itens ativos', value: totals.items, note: 'No catálogo' },
    { id: 'available', label: 'Disponíveis', value: totals.available, note: 'Liberados para uso' },
    { id: 'folders', label: 'Pastas ativas', value: totals.folders, note: 'Jogos cadastrados' },
    { id: 'plates', label: 'Placas físicas', value: totals.plates, note: 'Unidades registradas' },
  ];
  const secondary = [
    ['COBOL cadastrados', totals.cobols],
    ['Itens em pasta', totals.in_folder],
    ['Aguardando conferência', totals.unverified_plates],
    ['Em revisão', totals.review_plates],
    ['Danos em aberto', totals.open_defects],
  ];
  const attention = [
    { label: 'Conferência física', value: totals.unverified_plates, go: 'plates', tone: 'blue' },
    { label: 'Revisão técnica', value: totals.review_plates, go: 'reviews', tone: 'amber' },
    { label: 'Danos em aberto', value: totals.open_defects, go: 'plates', tone: 'red' },
  ];
  const movements = data?.recent_item_movements || [];
  const lastRead = updatedAt ? updatedAt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '—';

  return <motion.div className="cld-dashboard" initial={animate ? { opacity: 0, y: 8 } : false} animate={{ opacity: 1, y: 0 }} transition={{ duration: .28, ease: [0.22, 0.68, 0.08, 1] }}>
    <header className="cld-heading">
      <div>
        <span className="cld-eyebrow">Clichê Control <i /> Operação</span>
        <h1>Visão geral</h1>
        <p>Uma visão simples do estoque físico, dos itens e das pendências.</p>
      </div>
      <div className="cld-heading-actions">
        <span className="cld-last-read">{loading ? 'Atualizando…' : `Atualizado às ${lastRead}`}</span>
        <Button onClick={() => setRefreshKey(value => value + 1)} disabled={loading}>Atualizar</Button>
        <Button variant="primary" onClick={() => go('consult')}>Consultar item <span aria-hidden="true">↗</span></Button>
      </div>
    </header>

    {error && <div className="cld-inline-error" role="status"><span>{error}</span><Button size="small" onClick={() => setRefreshKey(value => value + 1)}>Tentar novamente</Button></div>}

    <section className="cld-search-card" aria-label="Consulta rápida do catálogo">
      <div className="cld-search-heading"><div><span className="cld-search-icon" aria-hidden="true">⌕</span><div><h2>Encontrar um item</h2><p>Pesquise por código, COBOL, impressão, GAR ou pasta.</p></div></div><span className="cld-search-hint">Busca operacional</span></div>
      <SearchBox value={query} onChange={setQuery} placeholder="Digite um código ou referência…" ariaLabel="Consultar por código, referência ou endereço" onSubmit={() => query.trim() && go('consult', query.trim())} />
    </section>

    <OperationalSchematic totals={totals} />

    <section className="cld-kpis" aria-label="Indicadores principais">
      {headline.map((item, index) => <motion.article className={`cld-kpi cld-kpi-${item.id}`} key={item.id} whileHover={animate ? { y: -2 } : undefined} transition={{ duration: .18 }}>
        <span className="cld-kpi-label">{item.label}</span>
        <strong>{COUNT.format(Number(item.value || 0))}</strong>
        <small>{item.note}</small>
        <i aria-hidden="true">{['◫', '✓', '▤', '▦'][index]}</i>
      </motion.article>)}
    </section>

    <section className="cld-secondary" aria-label="Indicadores complementares">
      {secondary.map(([label, value]) => <div key={label}><span>{label}</span><strong>{COUNT.format(Number(value || 0))}</strong></div>)}
    </section>

    <div className="cld-content-grid">
      <section className="cld-card cld-states-card" aria-labelledby="cld-states-title">
        <header className="cld-card-heading"><div><span className="cld-eyebrow">Custódia</span><h2 id="cld-states-title">Estado dos itens</h2><p>Último movimento registrado para cada código.</p></div><span className="cld-card-meta">Unidades</span></header>
        <div className="cld-state-list">
          {STATES.map(([key, label]) => {
            const value = Number(states[key] || 0);
            const ratio = Math.max(value ? 0.025 : 0, Math.min(1, value / maxState));
            return <div className="cld-state-row" key={key}>
              <span>{label}</span>
              <span className="cld-state-track"><i style={{ width: `${ratio * 100}%` }} /></span>
              <strong>{COUNT.format(value)}</strong>
            </div>;
          })}
        </div>
        <div className="cld-state-summary">
          <Badge tone="good">{COUNT.format(Number(totals.available || 0))} disponíveis</Badge>
          <Badge tone="info">{COUNT.format(Number(totals.in_folder || 0))} em pastas</Badge>
          <Badge tone="warning">{COUNT.format(Number(totals.with_clicheria || 0))} na Clicheria</Badge>
          <Badge tone="danger">{COUNT.format(Number(totals.damaged || 0))} danificadas</Badge>
        </div>
      </section>

      <section className="cld-card cld-attention-card" aria-labelledby="cld-attention-title">
        <header className="cld-card-heading"><div><span className="cld-eyebrow">Acompanhar</span><h2 id="cld-attention-title">Precisa de atenção</h2><p>Pendências que podem exigir uma ação.</p></div><span className="cld-attention-total">{COUNT.format(attention.reduce((sum, item) => sum + Number(item.value || 0), 0))}</span></header>
        <div className="cld-attention-list">
          {attention.map(item => <button type="button" key={item.label} className={`cld-attention-row ${item.tone}`} onClick={() => go(item.go)}>
            <span className="cld-attention-dot" aria-hidden="true" /><span>{item.label}</span><strong>{COUNT.format(Number(item.value || 0))}</strong><i aria-hidden="true">↗</i>
          </button>)}
        </div>
        <p className="cld-attention-note">Conferência física, revisão técnica e custódia são registros separados.</p>
      </section>
    </div>

    <section className="cld-card cld-activity-card" aria-labelledby="cld-activity-title">
      <header className="cld-card-heading cld-activity-heading"><div><span className="cld-eyebrow">Rastreabilidade</span><h2 id="cld-activity-title">Movimentações recentes</h2><p>Últimos registros realizados no sistema.</p></div><button type="button" className="cld-inline-link" onClick={() => go('history')}>Ver histórico <span aria-hidden="true">↗</span></button></header>
      <div className="cld-activity-table" role="table" aria-label="Movimentações recentes">
        <div className="cld-activity-head" role="row"><span role="columnheader">Código</span><span role="columnheader">Estado</span><span role="columnheader">Pasta / Local</span><span role="columnheader">OP</span><span role="columnheader">Data</span></div>
        <AnimatePresence initial={false} mode="popLayout">
          {movements.length ? movements.map((row, index) => <motion.div className="cld-activity-row" role="row" key={`${row.item_code}-${row.created_at}-${index}`} initial={animate ? { opacity: 0, y: 4 } : false} animate={{ opacity: 1, y: 0 }} transition={{ duration: .18, delay: Math.min(index * .025, .18) }}>
            <button className="cld-code-link" role="cell" onClick={() => openItem({ code: row.item_code })} aria-label={`Abrir ficha do item ${fmtCode(row.item_code)}`}>{fmtCode(row.item_code)} <span aria-hidden="true">↗</span></button>
            <span role="cell"><Badge tone="info">{labelState(row.new_state)}</Badge></span>
            <span role="cell">{row.folder_address || '—'}</span>
            <span role="cell" className="cld-op-value">{row.op_number || '—'}</span>
            <time role="cell">{fmtDate(row.created_at)}</time>
          </motion.div>) : <div className="cld-activity-empty"><span>Nenhuma movimentação recente</span><p>Os novos registros aparecerão aqui.</p></div>}
        </AnimatePresence>
      </div>
      <footer className="cld-activity-footer"><span>{COUNT.format(movements.length)} registro(s) nesta leitura</span><span>Fonte: histórico operacional</span></footer>
    </section>

    <aside className="cld-integrity-note"><span aria-hidden="true">ⓘ</span><p><strong>Integridade do estoque.</strong> Endereço e vínculo técnico não confirmam, por si só, a presença física de uma placa.</p><button type="button" onClick={() => go('reviews')}>Ver pendências</button></aside>
  </motion.div>;
}
