import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, LayoutGroup, MotionConfig, motion, useReducedMotion } from 'motion/react';
import { api } from '../services/api.ts';
import type { ApiRequestOptions, FormField, RouteState, User, UserPreferences, ViewId } from '../types/index.ts';
import { DEFAULT_PREFS, initials } from '../shared/index.ts';
import { resolveThemeKey } from '../shared/themes.ts';
import { routeVariants, springFor, transitionFor } from '../motion/system.ts';
import { MotionExperienceContext } from '../motion/context.tsx';
import { hashForRoute, isViewId, NAV, readRouteFromHash, VIEW_META } from './router.ts';
import { Button, Loading } from '../components/ui/index.tsx';
import FormModal from '../components/forms/FormModal.tsx';
import Brand from '../components/layout/Brand.tsx';
import Denied from '../components/layout/Denied.tsx';
import Login from '../components/layout/Login.tsx';
import Toast from '../components/feedback/Toast.tsx';
import ReadOnlyModal from '../components/modals/ReadOnlyModal.tsx';
import CommandPalette from '../components/navigation/CommandPalette.tsx';
import LiquidGlassOptics from '../components/layout/LiquidGlassOptics.tsx';

const Dashboard = lazy(() => import('../features/dashboard/Dashboard.tsx'));
const Catalog = lazy(() => import('../features/catalog/Catalog.tsx'));
const FolderPage = lazy(() => import('../features/folders/FolderPage.tsx'));
const Plates = lazy(() => import('../features/plates/Plates.tsx'));
const Movements = lazy(() => import('../features/movements/Movements.tsx'));
const History = lazy(() => import('../features/history/History.tsx'));
const Locator = lazy(() => import('../features/locator/Locator.tsx'));
const Relationships = lazy(() => import('../features/relationships/Relationships.tsx'));
const Register = lazy(() => import('../features/catalog/Registration.tsx'));
const Reviews = lazy(() => import('../features/revisions/Reviews.tsx'));
const Users = lazy(() => import('../features/administration/Users.tsx'));
const Integrations = lazy(() => import('../features/administration/Integrations.tsx'));
const Admin = lazy(() => import('../features/administration/Admin.tsx'));
const Audit = lazy(() => import('../features/administration/Audit.tsx'));
const Appearance = lazy(() => import('../features/preferences/Appearance.tsx'));
const ItemDrawer = lazy(() => import('../features/catalog/ItemDrawer.tsx'));

const ADMIN_VIEWS = new Set<ViewId>(['register', 'reviews', 'integrations', 'users', 'audit', 'admin']);
const NAV_GROUP_MARKS: Record<string, { mark: string; label: string }> = {
  OPERAÇÃO: { mark: '◫', label: 'Operação' },
  'CONTROLE FÍSICO': { mark: '▦', label: 'Controle físico' },
  ADMINISTRAÇÃO: { mark: '⌘', label: 'Administração' },
  PREFERÊNCIAS: { mark: '◈', label: 'Preferências' },
};

type ToastState = { message: string; type: 'success' | 'error' };
type FormConfig = {
  title: string;
  fields: FormField[];
  initial: Record<string, unknown>;
  note?: string;
  submitLabel?: string;
  onSubmit: (values: Record<string, any>) => Promise<void> | void;
};
type ApiUserResponse = { user: User; preferences?: UserPreferences };

function freshPreferences(): UserPreferences {
  return { ...DEFAULT_PREFS };
}

function safeMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

export default function App() {
  const [routeInitial] = useState<RouteState>(() => readRouteFromHash());
  const [phase, setPhase] = useState<'checking' | 'error' | 'login' | 'app'>('checking');
  const [user, setUser] = useState<User | null>(null);
  const [view, setView] = useState<ViewId>(routeInitial.view);
  const [initialQuery, setInitialQuery] = useState(routeInitial.query);
  const [toastState, setToastState] = useState<ToastState | null>(null);
  const [modal, setModal] = useState<FormConfig | null>(null);
  const [detailModal, setDetailModal] = useState<{ title: string; data: unknown } | null>(null);
  const [drawerItem, setDrawerItem] = useState<any>(null);
  const [prefs, setPrefs] = useState<UserPreferences>(freshPreferences);
  const [savedPrefs, setSavedPrefs] = useState<UserPreferences>(freshPreferences);
  const [commandOpen, setCommandOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [navGroupOverride, setNavGroupOverride] = useState<string | null>(null);
  const [startupError, setStartupError] = useState('');
  const [apiOnline, setApiOnline] = useState(true);
  const reduced = useReducedMotion();
  const toastTimer = useRef<number | null>(null);
  const contentRef = useRef<HTMLDivElement | null>(null);
  const sidebarRef = useRef<HTMLElement | null>(null);
  const topbarRef = useRef<HTMLElement | null>(null);
  const apiCall = useCallback((path: string, options?: ApiRequestOptions) => api<any>(path, options), []);
  const motionProfile = useMemo(() => ({
    intensity: prefs.animation_intensity === 'normal' && prefs.visual_intensity === 'vivid' ? 'vivid' : (prefs.animation_intensity || 'subtle'),
    visualIntensity: prefs.visual_intensity || 'standard',
    flair: !!prefs.motion_flair,
    reduced: reduced === true,
    enabled: prefs.animation_intensity !== 'off' && reduced !== true,
  }), [prefs.animation_intensity, prefs.visual_intensity, prefs.motion_flair, reduced]);

  const toast = useCallback((message: string, type: 'success' | 'error' = 'success') => {
    setToastState({ message, type });
    if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToastState(null), 4300);
  }, []);

  const applyPrefs = useCallback((value: UserPreferences) => {
    const root = document.documentElement;
    root.dataset.theme = resolveThemeKey(value.theme);
    root.dataset.anim = value.animation_intensity || 'subtle';
    if (reduced) root.dataset.motion = 'reduced';
    else delete root.dataset.motion;
    root.dataset.density = value.density || 'normal';
    root.dataset.intensity = value.visual_intensity || 'standard';
    root.classList.toggle('fx-glass', !!value.glass_effects);
    root.classList.toggle('fx-bg', !!value.background_effects);
    root.classList.toggle('fx-gradients', !!value.gradients);
    root.classList.toggle('fx-motion', !!value.motion_flair && value.animation_intensity !== 'off' && !reduced);
    const accent = value.accent_color || '';
    const primary = value.primary_color || '';
    if (/^#[0-9a-f]{6}$/i.test(accent) && accent.toLowerCase() !== DEFAULT_PREFS.accent_color) {
      root.style.setProperty('--theme-accent', accent);
      root.style.setProperty('--accent', accent);
    } else {
      root.style.removeProperty('--theme-accent');
      root.style.removeProperty('--accent');
    }
    if (/^#[0-9a-f]{6}$/i.test(primary) && primary.toLowerCase() !== DEFAULT_PREFS.primary_color) {
      root.style.setProperty('--theme-primary', primary);
      root.style.setProperty('--primary', primary);
    } else {
      root.style.removeProperty('--theme-primary');
      root.style.removeProperty('--primary');
    }
  }, [reduced]);

  const go = useCallback((next: ViewId | string, query = '') => {
    const normalized = isViewId(next) ? next : 'dashboard';
    const nextQuery = normalized === 'consult' ? query.trim() : '';
    const hash = hashForRoute(normalized, nextQuery);
    if (window.location.hash !== hash) {
      window.history.pushState({ reactView: normalized }, '', `${window.location.pathname}${window.location.search}${hash}`);
    }
    setView(normalized);
    setInitialQuery(nextQuery);
    setDrawerItem(null);
    setCommandOpen(false);
    window.requestAnimationFrame(() => contentRef.current?.scrollTo?.({ top: 0, behavior: reduced ? 'auto' : 'smooth' }));
  }, [reduced]);

  const clearSession = useCallback(() => {
    setUser(null);
    setPrefs(freshPreferences());
    setSavedPrefs(freshPreferences());
    setDrawerItem(null);
    setModal(null);
    setDetailModal(null);
    setCommandOpen(false);
    setView('dashboard');
    setInitialQuery('');
    window.history.replaceState({ reactView: 'dashboard' }, '', `${window.location.pathname}${window.location.search}${hashForRoute('dashboard')}`);
  }, []);

  useEffect(() => {
    let alive = true;
    void (async () => {
      try {
        await apiCall('/api/csrf');
        const me = await apiCall('/api/auth/me') as ApiUserResponse;
        if (!alive) return;
        const preferences = me.preferences || freshPreferences();
        setUser(me.user);
        setPrefs(preferences);
        setSavedPrefs(preferences);
        setPhase('app');
      } catch (error) {
        if (!alive) return;
        const status = (error as { status?: number })?.status;
        if (status === 401) {
          setPhase('login');
        } else {
          setStartupError(safeMessage(error, 'Falha ao conectar ao servidor.'));
          setPhase('error');
        }
      }
    })();

    const expire = () => {
      clearSession();
      setPhase('login');
    };
    const online = () => setApiOnline(true);
    const offline = () => setApiOnline(false);
    window.addEventListener('cc:auth-expired', expire);
    window.addEventListener('cc:api-online', online);
    window.addEventListener('cc:api-offline', offline);
    return () => {
      alive = false;
      window.removeEventListener('cc:auth-expired', expire);
      window.removeEventListener('cc:api-online', online);
      window.removeEventListener('cc:api-offline', offline);
      if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
    };
  }, [apiCall, clearSession]);

  useEffect(() => { applyPrefs(prefs); }, [prefs, applyPrefs]);

  useEffect(() => {
    const openItem = (event: Event) => setDrawerItem((event as CustomEvent).detail);
    window.addEventListener('cc:open-item', openItem);
    return () => window.removeEventListener('cc:open-item', openItem);
  }, []);

  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setCommandOpen(true);
      }
      if (event.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes((document.activeElement as HTMLElement | null)?.tagName || '')) {
        event.preventDefault();
        setCommandOpen(true);
      }
      if (event.altKey && /^[1-6]$/.test(event.key)) {
        const shortcuts: ViewId[] = ['dashboard', 'consult', 'folders', 'movements', 'history', 'locator'];
        go(shortcuts[Number(event.key) - 1]);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [go]);

  useEffect(() => {
    const syncRoute = () => {
      const route = readRouteFromHash();
      setView(route.view);
      setInitialQuery(route.query);
      setDrawerItem(null);
      setModal(null);
      setDetailModal(null);
      setCommandOpen(false);
      window.requestAnimationFrame(() => contentRef.current?.scrollTo?.({ top: 0, behavior: reduced ? 'auto' : 'smooth' }));
    };
    window.addEventListener('popstate', syncRoute);
    window.addEventListener('hashchange', syncRoute);
    return () => {
      window.removeEventListener('popstate', syncRoute);
      window.removeEventListener('hashchange', syncRoute);
    };
  }, [reduced]);

  useEffect(() => { setNavGroupOverride(null); }, [view, user?.role]);

  async function login(username: string, password: string) {
    await apiCall('/api/csrf');
    const result = await apiCall('/api/auth/login', { method: 'POST', body: { username, password } }) as ApiUserResponse;
    const preferences = result.preferences || freshPreferences();
    setUser(result.user);
    setPrefs(preferences);
    setSavedPrefs(preferences);
    setPhase('app');
    setView('dashboard');
    setInitialQuery('');
    window.history.replaceState({ reactView: 'dashboard' }, '', `${window.location.pathname}${window.location.search}${hashForRoute('dashboard')}`);
    toast(`Bem-vindo, ${result.user.full_name}.`);
  }

  async function logout() {
    try { await apiCall('/api/auth/logout', { method: 'POST', body: {} }); } catch { /* A sessão local sempre é encerrada. */ }
    clearSession();
    setPhase('login');
  }

  const openForm = useCallback((title: string, fields: FormField[], initial: Record<string, unknown>, onSubmit: FormConfig['onSubmit'], options: { note?: string; submitLabel?: string } = {}) => {
    setModal({ title, fields, initial, note: options.note, submitLabel: options.submitLabel, onSubmit });
  }, []);
  const closeModal = useCallback(() => setModal(null), []);

  if (phase === 'checking') return <div className="cc-startup"><div className="cc-startup-mark">C</div><span>Conectando ao Clichê Control</span><Loading /></div>;
  if (phase === 'error') return <main className="cc-startup cc-startup-error" role="alert"><div className="cc-startup-mark">!</div><span>Não foi possível conectar ao servidor</span><p>{startupError}</p><div className="cc-row-actions"><Button variant="primary" onClick={() => window.location.reload()}>Tentar novamente</Button><Button onClick={() => setPhase('login')}>Ir para login</Button></div></main>;
  if (phase === 'login') return <><Login onLogin={login} toast={toast} /><Toast state={toastState} onClose={() => setToastState(null)} /></>;
  if (!user) return <div className="cc-startup" role="status">Validando sessão…</div>;

  const isAdmin = user.role === 'admin';
  const liquidGlassOpticsEnabled = resolveThemeKey(prefs.theme) === 'liquid-glass' && prefs.glass_effects === true;
  const visibleGroups = NAV.filter(group => !group.admin || isAdmin);
  const routeGroup = visibleGroups.find(group => group.items.some(item => item.id === view));
  const activeNavGroup = visibleGroups.find(group => group.group === navGroupOverride) || routeGroup || visibleGroups[0];
  const selectNavGroup = (group: string) => {
    setNavGroupOverride(group);
    if (sidebarCollapsed) setSidebarCollapsed(false);
  };

  const viewProps = {
    apiCall,
    user,
    toast,
    openForm,
    go,
    openItem: setDrawerItem,
    openDetail: (title: string, data: unknown) => setDetailModal({ title, data }),
  };
  const viewPropsWithPreferences = { ...viewProps, prefs, setPrefs, saved: savedPrefs, setSaved: setSavedPrefs };
  const adminDenied = ADMIN_VIEWS.has(view) && !isAdmin;
  let page;
  if (adminDenied) page = <Denied />;
  else if (view === 'consult') page = <Catalog {...viewProps} initialQuery={initialQuery} />;
  else if (view === 'appearance') page = <Appearance {...viewPropsWithPreferences} />;
  else if (view === 'dashboard') page = <Dashboard {...viewProps} />;
  else if (view === 'folders') page = <FolderPage {...viewProps} />;
  else if (view === 'plates') page = <Plates {...viewProps} />;
  else if (view === 'movements') page = <Movements {...viewProps} />;
  else if (view === 'history') page = <History {...viewProps} />;
  else if (view === 'locator') page = <Locator {...viewProps} />;
  else if (view === 'relationships') page = <Relationships {...viewProps} />;
  else if (view === 'register') page = <Register {...viewProps} />;
  else if (view === 'reviews') page = <Reviews {...viewProps} />;
  else if (view === 'users') page = <Users {...viewProps} />;
  else if (view === 'integrations') page = <Integrations {...viewProps} />;
  else if (view === 'audit') page = <Audit {...viewProps} />;
  else page = <Admin {...viewProps} />;

  return (
    <MotionExperienceContext.Provider value={motionProfile}>
    <MotionConfig reducedMotion={prefs.animation_intensity === 'off' ? 'always' : 'user'} transition={transitionFor(motionProfile.intensity, reduced === true)}>
      <a className="cc-skip-link" href="#cc-main-content">Pular para o conteúdo</a>
      <div className={`cc-app${sidebarCollapsed ? ' is-collapsed' : ''}`}>
        <aside ref={sidebarRef} className="cc-sidebar" aria-label="Navegação principal">
          {liquidGlassOpticsEnabled && <LiquidGlassOptics targetRef={sidebarRef} sceneRef={contentRef} mode="sidebar" />}
          <div className="cc-sidebar-rail" aria-label="Áreas do sistema">
            <button type="button" className="cc-rail-brand" onClick={() => go('dashboard')} aria-label="Clichê Control — visão geral" title="Visão geral"><span>CC</span></button>
            <LayoutGroup id="cc-navigation-areas"><div className="cc-rail-groups">
              {visibleGroups.map(group => {
                const mark = NAV_GROUP_MARKS[group.group] || { mark: '•', label: group.group };
                const selected = activeNavGroup?.group === group.group;
                return <button key={group.group} type="button" className={`cc-rail-area${selected ? ' active' : ''}`} aria-label={mark.label} aria-pressed={selected} title={mark.label} onClick={() => selectNavGroup(group.group)}>
                  {selected && <motion.span aria-hidden="true" className="cc-rail-active" layoutId="cc-rail-active" transition={springFor(reduced === true, prefs.visual_intensity === 'vivid')} />}
                  <i aria-hidden="true">{mark.mark}</i><small>{String(visibleGroups.indexOf(group) + 1).padStart(2, '0')}</small><span>{mark.label}</span>
                </button>;
              })}
            </div></LayoutGroup>
            <button type="button" className="cc-rail-collapse" onClick={() => setSidebarCollapsed(value => !value)} aria-label={sidebarCollapsed ? 'Expandir navegação' : 'Recolher navegação'} aria-expanded={!sidebarCollapsed} title={sidebarCollapsed ? 'Expandir navegação' : 'Recolher navegação'}>{sidebarCollapsed ? '↗' : '↙'}</button>
          </div>
          <div className="cc-sidebar-panel">
            <Brand />
            <div className="cc-sidebar-meta"><span className={`cc-status-dot${apiOnline ? '' : ' offline'}`} /> {apiOnline ? 'SISTEMA CONECTADO' : 'SEM CONEXÃO COM API'} <b>{apiOnline ? 'ON' : 'OFF'}</b></div>
            <nav aria-label={`Seções · ${NAV_GROUP_MARKS[activeNavGroup?.group]?.label || activeNavGroup?.group}`}>
              <LayoutGroup id="cc-navigation-links"><div className="cc-nav-group" key={activeNavGroup?.group}>
                <span>{activeNavGroup?.group}</span>
                {activeNavGroup?.items.map(item => <button key={item.id} type="button" title={item.label} aria-current={view === item.id ? 'page' : undefined} className={view === item.id ? 'active' : ''} onClick={() => go(item.id)}>{view === item.id && <motion.span aria-hidden="true" className="cc-nav-active" layoutId="cc-nav-active" transition={springFor(reduced === true, prefs.visual_intensity === 'vivid')} />}
                  <i aria-hidden="true">{item.icon}</i><span>{item.label}</span>{item.id === 'reviews' && isAdmin ? <b className="cc-nav-alert" aria-label="Revisões pendentes">!</b> : null}
                </button>)}
              </div></LayoutGroup>
            </nav>
            <div className="cc-sidebar-foot"><span>CLICHÊ CONTROL</span><b>REACT · VISUAL EXPERIENCE 3.1</b><small>API compartilhada · dados atuais</small></div>
          </div>
        </aside>

        <main className="cc-main">
          <header ref={topbarRef} className="cc-topbar">
            {liquidGlassOpticsEnabled && <LiquidGlassOptics targetRef={topbarRef} sceneRef={contentRef} mode="topbar" />}
            <div className="cc-topbar-leading">
              <button type="button" className="cc-sidebar-toggle" onClick={() => setSidebarCollapsed(value => !value)} aria-label={sidebarCollapsed ? 'Expandir menu' : 'Recolher menu'} aria-expanded={!sidebarCollapsed} title={sidebarCollapsed ? 'Expandir menu' : 'Recolher menu'}>{sidebarCollapsed ? '☰' : '‹'}</button>
              <div className="cc-breadcrumb"><span>PP PRINT</span><i>/</i><strong>{VIEW_META[view]?.[1] || view}</strong></div>
            </div>
            <div className="cc-top-actions">
              <button type="button" className="cc-command-trigger" onClick={() => setCommandOpen(true)} aria-label="Abrir busca de telas e ações"><span>⌕</span><b>Buscar tela ou ação…</b><kbd>CTRL K</kbd></button>
              <span className={`cc-live${apiOnline ? '' : ' offline'}`} role="status"><i /> {apiOnline ? 'API ONLINE' : 'API DESCONECTADA'}</span>
              <button type="button" className="cc-user-menu" onClick={() => go('appearance')} aria-label={`Preferências de ${user.full_name}`}><span className="cc-avatar">{initials(user.full_name)}</span><span><b>{user.full_name}</b><small>{isAdmin ? 'ADMINISTRADOR' : 'OPERADOR'}</small></span><em aria-hidden="true">⌄</em></button>
              <Button size="small" onClick={logout}>Sair</Button>
            </div>
          </header>

          <div className="cc-content" id="cc-main-content" tabIndex={-1} ref={contentRef}>
            <AnimatePresence mode="wait" initial={false}>
              <motion.div key={view} className="cc-page-body" variants={routeVariants} initial="initial" animate="enter" exit="exit" transition={transitionFor(motionProfile.intensity, reduced === true)}>
                <Suspense fallback={<Loading label="Abrindo módulo…" />}>{page}</Suspense>
              </motion.div>
            </AnimatePresence>
          </div>

          <footer className="cc-statusbar"><span className={apiOnline ? 'cc-api-state' : 'cc-api-state offline'}><i /> {apiOnline ? 'CONECTADO AO BACKEND' : 'API INDISPONÍVEL · TENTANDO RECONEXÃO'}</span><span>{new Intl.DateTimeFormat('pt-BR', { dateStyle: 'full' }).format(new Date())}</span><span>VISUAL EXPERIENCE 3.1</span></footer>
        </main>

        <CommandPalette open={commandOpen} groups={visibleGroups} onClose={() => setCommandOpen(false)} onNavigate={target => go(target)} onSearch={query => go('consult', query)} />
        {modal && <AnimatePresence><FormModal key="cc-form" config={modal} onClose={closeModal} onToast={toast} /></AnimatePresence>}
        {detailModal && <AnimatePresence><ReadOnlyModal detail={detailModal} onClose={() => setDetailModal(null)} /></AnimatePresence>}
        {drawerItem && <AnimatePresence><ItemDrawer key={drawerItem.code || drawerItem.item_code || drawerItem.id} item={drawerItem} apiCall={apiCall} user={user} onClose={() => setDrawerItem(null)} toast={toast} openForm={openForm} refresh={() => {}} /></AnimatePresence>}
        <Toast state={toastState} onClose={() => setToastState(null)} />
      </div>
    </MotionConfig>
    </MotionExperienceContext.Provider>
  );
}
