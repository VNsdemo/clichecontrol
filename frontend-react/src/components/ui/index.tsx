import React from 'react';
import { VIEW_META } from '../../app/router.ts';

type ButtonProps = {
  children?: React.ReactNode;
  onClick?: React.MouseEventHandler<HTMLButtonElement>;
  variant?: string;
  size?: string;
  disabled?: boolean;
  type?: React.ButtonHTMLAttributes<HTMLButtonElement>['type'];
  title?: string;
};
type SearchBoxProps = {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  onSubmit?: () => void;
  ariaLabel?: string;
};
type PageTitleProps = { view: string; actions?: React.ReactNode };
type PanelProps = {
  title?: React.ReactNode;
  sub?: React.ReactNode;
  actions?: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
};

export function Icon({ children }: { children?: React.ReactNode }) {
  return <span className="cc-icon" aria-hidden="true">{children}</span>;
}

export function Badge({ children, tone = 'neutral' }: { children?: React.ReactNode; tone?: string }) {
  return <span className={`cc-badge ${tone}`}>{children}</span>;
}

export function Button({ children, onClick, variant = 'secondary', size = '', disabled = false, type = 'button', title = '' }: ButtonProps) {
  return <button type={type} title={title} disabled={disabled} className={`cc-btn ${variant} ${size}`} onClick={onClick}>{children}</button>;
}

export function PageTitle({ view, actions }: PageTitleProps) {
  const [eyebrow, title, desc] = VIEW_META[view] || ['Clichê Control', view, ''];
  return <div className="cc-page-title"><div><span className="cc-eyebrow">{eyebrow}</span><h1>{title}</h1><p>{desc}</p></div>{actions && <div className="cc-page-actions">{actions}</div>}</div>;
}

export function Panel({ title, sub, actions, children, className = '' }: PanelProps) {
  return <section className={`cc-panel ${className}`}><header className="cc-panel-head"><div>{title && <h2>{title}</h2>}{sub && <p>{sub}</p>}</div>{actions && <div className="cc-panel-actions">{actions}</div>}</header>{children}</section>;
}

export function Empty({ title = 'Nada por aqui', desc = 'Nenhum registro encontrado para os filtros atuais.' }: { title?: string; desc?: string }) {
  return <div className="cc-empty" role="status"><span aria-hidden="true">∅</span><strong>{title}</strong><p>{desc}</p></div>;
}

export function Loading({ label = 'Carregando dados...' }: { label?: string }) {
  return <div className="cc-loading" role="status" aria-live="polite"><i aria-hidden="true"/><span>{label}</span></div>;
}

export function SearchBox({ value, onChange, placeholder = 'Buscar...', onSubmit, ariaLabel = 'Buscar registros' }: SearchBoxProps) {
  return <form className="cc-search" role="search" onSubmit={event => { event.preventDefault(); onSubmit?.(); }}><Icon>⌕</Icon><input type="search" value={value} onChange={event => onChange(event.target.value)} placeholder={placeholder} aria-label={ariaLabel} autoComplete="off" spellCheck={false}/>{value && <button type="button" aria-label="Limpar busca" onClick={() => onChange('')}>×</button>}<kbd>ENTER</kbd></form>;
}

export function Pager({ offset, total, limit, onChange }: { offset: number; total: number; limit: number; onChange: (offset: number) => void }) {
  if (total <= limit) return <div className="cc-pager"><span>{total.toLocaleString('pt-BR')} registro(s)</span></div>;
  return <div className="cc-pager"><span>{(offset + 1).toLocaleString('pt-BR')}–{Math.min(offset + limit, total).toLocaleString('pt-BR')} de {total.toLocaleString('pt-BR')}</span><div><Button size="small" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>Anterior</Button><Button size="small" disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>Próxima</Button></div></div>;
}
