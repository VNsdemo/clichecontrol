import type { RouteState, ViewId } from '../types/index.ts';

export interface NavItem {
  id: ViewId;
  label: string;
  icon: string;
}

export interface NavGroup {
  group: string;
  admin?: boolean;
  items: NavItem[];
}

export const VIEW_META = {
  dashboard: ['CENTRAL OPERACIONAL', 'Visão geral', 'O que está acontecendo no estoque físico e nos itens.'],
  consult: ['CATÁLOGO + LOCALIZAÇÃO', 'Consulta operacional', 'Pesquise primeiro pelo código do item, COBOL, impressão, GAR ou endereço.'],
  folders: ['ESTOQUE FÍSICO', 'Pastas e jogos', 'Uma pasta representa um jogo. Os códigos e as placas permanecem vinculados individualmente.'],
  movements: ['PRODUÇÃO / CLICHERIA', 'Movimentações', 'Retirada e retorno de placas, em lote ou seleção individual.'],
  history: ['RASTREABILIDADE', 'Histórico', 'Eventos do item e trilha de movimentações das placas.'],
  locator: ['IDENTIFICAÇÃO FÍSICA', 'Localizador / PDF', 'Selecione códigos para emitir identificadores em PDF A4 paisagem.'],
  relationships: ['ENGENHARIA DE PRODUTO', 'Aproveitamentos', 'Entenda pares frente/verso e compartilhamentos reais de placas.'],
  plates: ['ESTOQUE FÍSICO', 'Placas físicas', 'Disponibilidade, custódia, conferência, danos e versões.'],
  register: ['CADASTRO', 'Cadastro e correções', 'Crie pastas, organize códigos e registre correções manuais com justificativa.'],
  reviews: ['QUALIDADE DA ORIGEM', 'Revisões pendentes', 'Resolva divergências técnicas e pendências importadas sem adivinhar dados.'],
  integrations: ['INTEGRAÇÃO CONTROLADA', 'DBFTP e fontes', 'Análise primeiro; aplicação somente após autorização explícita.'],
  users: ['GOVERNANÇA', 'Usuários e acessos', 'Contas individuais e perfis ADM / Operador.'],
  audit: ['GOVERNANÇA', 'Auditoria', 'Registro de alterações, importações e operações críticas.'],
  admin: ['ADMINISTRAÇÃO', 'Configurações ADM', 'Contadores persistentes, importações e status operacional.'],
  appearance: ['PREFERÊNCIAS INDIVIDUAIS', 'Aparência', 'A identidade visual e o comportamento pertencem à conta autenticada.'],
} as const satisfies Record<ViewId, readonly [string, string, string]>;

export const VIEW_IDS = new Set<ViewId>(Object.keys(VIEW_META) as ViewId[]);

export const NAV: NavGroup[] = [
  { group: 'OPERAÇÃO', items: [
    { id: 'dashboard', label: 'Visão geral', icon: '◫' },
    { id: 'consult', label: 'Consulta operacional', icon: '⌕' },
    { id: 'folders', label: 'Pastas e jogos', icon: '▤' },
    { id: 'movements', label: 'Movimentações', icon: '⇄' },
    { id: 'history', label: 'Histórico', icon: '◷' },
    { id: 'locator', label: 'Localizador / PDF', icon: '▧' },
  ] },
  { group: 'CONTROLE FÍSICO', items: [
    { id: 'relationships', label: 'Aproveitamentos', icon: '⌘' },
    { id: 'plates', label: 'Placas físicas', icon: '▦' },
  ] },
  { group: 'ADMINISTRAÇÃO', admin: true, items: [
    { id: 'register', label: 'Cadastro e correções', icon: '＋' },
    { id: 'reviews', label: 'Revisões pendentes', icon: '⚑' },
    { id: 'integrations', label: 'Integrações / DBFTP', icon: '⇄' },
    { id: 'users', label: 'Usuários e acessos', icon: '♙' },
    { id: 'audit', label: 'Auditoria', icon: '≡' },
    { id: 'admin', label: 'Configurações ADM', icon: '⚙' },
  ] },
  { group: 'PREFERÊNCIAS', items: [{ id: 'appearance', label: 'Aparência', icon: '◈' }] },
];

export function isViewId(value: string): value is ViewId {
  return VIEW_IDS.has(value as ViewId);
}

export function readRouteFromHash(hash = window.location.hash): RouteState {
  const raw = String(hash || '').replace(/^#\/?/, '');
  const [screen, queryString = ''] = raw.split('?', 2);
  const params = new URLSearchParams(queryString);
  const view = isViewId(screen) ? screen : 'dashboard';
  return { view, query: view === 'consult' ? (params.get('q') || '') : '' };
}

export function hashForRoute(view: ViewId, query = ''): string {
  const params = new URLSearchParams();
  if (view === 'consult' && query.trim()) params.set('q', query.trim());
  const suffix = params.toString();
  return `#/${view}${suffix ? `?${suffix}` : ''}`;
}
