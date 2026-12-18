import {api, post, patch, fmtDate, esc} from './api.js';

const $ = (sel, root=document) => root.querySelector(sel);
const $$ = (sel, root=document) => [...root.querySelectorAll(sel)];
let currentUser = null;
let currentView = 'dashboard';
let folderCache = [];
let plateCache = [];
let plateTotal = 0;
let plateListState = { q: '', availability: '', offset: 0 };
let currentFolderId = null;
let registerSeedCode = '';
let locatorSelected = new Set();
let locatorItems = [];

const PREF_DEFAULTS = {
  theme: 'industrial-command',
  animation_intensity: 'normal',
  glass_effects: false,
  accent_color: '#ffb020',
  primary_color: '#f97316',
  density: 'normal',
  visual_intensity: 'standard',
  gradients: false,
  motion_flair: false,
  background_effects: false
};
const THEME_ALIASES = {
  'industrial-dark': 'industrial-command',
  'liquid-glass': 'liquid-glass',
  'clean-light': 'precision-light',
  'minimal-dark': 'blueprint-studio',
  'midnight-blue': 'midnight-control',
  'graphite-pro': 'graphite-executive',
  'aurora-glass': 'liquid-glass',
  'obsidian-motion': 'industrial-command',
  'porcelain-light': 'precision-light'
};
const THEME_CATALOG = [
  ['industrial-command', 'Industrial Command', 'Grafite e aço com laranja industrial; raios retos e hierarquia técnica.'],
  ['liquid-glass', 'Liquid Glass', 'Transparências, profundidade e iluminação azul-violeta sobre fundo noturno.'],
  ['precision-light', 'Precision Light', 'Claro sofisticado e minimalista, com sombras suaves e contraste rigoroso.'],
  ['midnight-control', 'Midnight Control', 'Azul profundo com ciano e brilhos de controle tecnológico.'],
  ['graphite-executive', 'Graphite Executive', 'Monocromático corporativo, elegante, com navegação em caixa alta.'],
  ['blueprint-studio', 'Blueprint Studio', 'Prancheta técnica: grade de projeto, ciano de planta e destaque marcador.']
];
const THEME_PALETTES = {
  'industrial-command': { primary: '#f97316', accent: '#ffb020' },
  'liquid-glass': { primary: '#38bdf8', accent: '#a78bfa' },
  'precision-light': { primary: '#1f6feb', accent: '#8a5a00' },
  'midnight-control': { primary: '#22d3ee', accent: '#38bdf8' },
  'graphite-executive': { primary: '#8b929c', accent: '#e8eaed' },
  'blueprint-studio': { primary: '#4cc2ff', accent: '#f5c542' }
};
let userPrefs = { ...PREF_DEFAULTS };
let savedPrefs = { ...PREF_DEFAULTS };
let modalFocusReturn = null;
let modalFocusTrap = null;

function normalizePrefs(data) {
  const p = data && typeof data === 'object' ? data : {};
  const themes = THEME_CATALOG.map(t => t[0]);
  const requestedTheme = THEME_ALIASES[String(p.theme || '').trim().toLowerCase()] || String(p.theme || '').trim().toLowerCase();
  const theme = themes.includes(requestedTheme) ? requestedTheme : PREF_DEFAULTS.theme;
  const anim = ['off', 'subtle', 'normal'].includes(p.animation_intensity) ? p.animation_intensity : PREF_DEFAULTS.animation_intensity;
  const density = ['compact', 'normal', 'relaxed'].includes(p.density) ? p.density : PREF_DEFAULTS.density;
  const intensity = ['muted', 'standard', 'vivid'].includes(p.visual_intensity) ? p.visual_intensity : PREF_DEFAULTS.visual_intensity;
  const hex = v => /^#[0-9a-fA-F]{6}$/.test(String(v || '')) ? String(v).toLowerCase() : null;
  return {
    theme,
    animation_intensity: anim,
    glass_effects: p.glass_effects === true,
    accent_color: hex(p.accent_color) || PREF_DEFAULTS.accent_color,
    primary_color: hex(p.primary_color) || PREF_DEFAULTS.primary_color,
    density,
    visual_intensity: intensity,
    gradients: p.gradients === true,
    motion_flair: p.motion_flair === true,
    background_effects: p.background_effects === true
  };
}
function shadeHex(hex, factor) {
  const n = parseInt(String(hex).replace('#', ''), 16);
  const mix = c => Math.max(0, Math.min(255, Math.round(factor < 0 ? c * (1 + factor) : c + (255 - c) * factor)));
  const r = mix((n >> 16) & 255), g = mix((n >> 8) & 255), b = mix(n & 255);
  return `#${[r, g, b].map(x => x.toString(16).padStart(2, '0')).join('')}`;
}
function hexAlpha(hex, alpha) {
  const n = parseInt(String(hex).replace('#', ''), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`;
}
function applyPrefs(prefs) {
  const p = normalizePrefs(prefs);
  const root = document.documentElement;
  root.dataset.theme = p.theme;
  root.dataset.anim = p.animation_intensity;
  root.dataset.density = p.density;
  root.dataset.intensity = p.visual_intensity;
  root.classList.toggle('fx-glass', p.glass_effects);
  root.classList.toggle('fx-bg', p.background_effects);
  root.classList.toggle('fx-depth', p.gradients);
  root.classList.toggle('fx-motion', p.motion_flair && p.animation_intensity !== 'off');
  root.style.setProperty('--accent', p.accent_color);
  root.style.setProperty('--accent-hover', shadeHex(p.accent_color, -0.18));
  root.style.setProperty('--accent-border', shadeHex(p.accent_color, -0.40));
  root.style.setProperty('--accent-bg', hexAlpha(p.accent_color, 0.14));
  root.style.setProperty('--primary', p.primary_color);
  root.style.setProperty('--primary-hover', shadeHex(p.primary_color, -0.18));
  root.style.setProperty('--primary-border', shadeHex(p.primary_color, -0.42));
  root.style.setProperty('--primary-bg', hexAlpha(p.primary_color, 0.16));
  syncAppearancePreview(p);
  updateNavIndicator(false);
}
// A iluminação do Liquid Glass acompanha o cursor sem depender de bibliotecas externas.
let glassPointerFrame = 0;
let glassPointerEvent = null;
document.addEventListener('pointermove', event => {
  if (document.documentElement.dataset.theme !== 'liquid-glass' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  glassPointerEvent = event;
  if (glassPointerFrame) return;
  glassPointerFrame = requestAnimationFrame(() => {
    if (glassPointerEvent) {
      const x = Math.round((glassPointerEvent.clientX / Math.max(1, window.innerWidth)) * 100);
      const y = Math.round((glassPointerEvent.clientY / Math.max(1, window.innerHeight)) * 100);
      document.documentElement.style.setProperty('--glass-pointer-x', `${x}%`);
      document.documentElement.style.setProperty('--glass-pointer-y', `${y}%`);
    }
    glassPointerFrame = 0;
  });
}, {passive:true});

let pointerDetailFrame = 0;
let pointerDetailEvent = null;
let previousPointerDetailTarget = null;
const pointerDetailSelector = '.data-table tbody td,.stat-card,.folder-card,.task-card';
document.addEventListener('pointermove', event => {
  const root = document.documentElement;
  if (!root.classList.contains('fx-motion') || root.dataset.anim === 'off' ||
      event.pointerType === 'touch' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const origin = event.target instanceof Element ? event.target : null;
  const target = origin?.closest(pointerDetailSelector);
  if (!target) return;
  pointerDetailEvent = event;
  if (pointerDetailFrame) return;
  pointerDetailFrame = requestAnimationFrame(() => {
    const currentOrigin = pointerDetailEvent?.target instanceof Element ? pointerDetailEvent.target : null;
    const currentTarget = currentOrigin?.closest(pointerDetailSelector);
    if (currentTarget?.isConnected) {
      const rect = currentTarget.getBoundingClientRect();
      const x = Math.max(0, Math.min(100, ((pointerDetailEvent.clientX - rect.left) / Math.max(1, rect.width)) * 100));
      const y = Math.max(0, Math.min(100, ((pointerDetailEvent.clientY - rect.top) / Math.max(1, rect.height)) * 100));
      currentTarget.style.setProperty('--ccn-spot-x', `${x.toFixed(1)}%`);
      currentTarget.style.setProperty('--ccn-spot-y', `${y.toFixed(1)}%`);
      currentTarget.classList.add('ccn-pointer-active');
      previousPointerDetailTarget = currentTarget;
    }
    pointerDetailFrame = 0;
  });
}, { passive: true });
document.addEventListener('pointerout', event => {
  const origin = event.target instanceof Element ? event.target : null;
  const target = origin?.closest(pointerDetailSelector);
  if (!target || (event.relatedTarget instanceof Node && target.contains(event.relatedTarget))) return;
  target.classList.remove('ccn-pointer-active');
  if (previousPointerDetailTarget === target) previousPointerDetailTarget = null;
});
window.addEventListener('resize', () => updateNavIndicator(false), { passive: true });
$('#sidebar')?.addEventListener('scroll', () => updateNavIndicator(false), { passive: true });

function syncAppearancePreview(prefs = userPrefs) {
  const title = $('#appearance-preview-title');
  if (!title) return;
  const selected = THEME_CATALOG.find(([key]) => key === prefs.theme);
  title.textContent = selected?.[1] || 'Industrial Command';
  const state = $('#appearance-preview-state');
  if (state) {
    const dirty = JSON.stringify(normalizePrefs(prefs)) !== JSON.stringify(normalizePrefs(savedPrefs));
    state.textContent = dirty ? 'PRÉVIA ATIVA · ALTERAÇÕES NÃO SALVAS' : 'IDENTIDADE SALVA NA SUA CONTA';
    state.classList.toggle('is-unsaved', dirty);
  }
  $$('.tg-card').forEach(card => {
    const active = card.dataset.themeCard === prefs.theme;
    card.classList.toggle('selected', active);
    card.setAttribute('aria-pressed', String(active));
    const label = $('.tg-check', card);
    if (label) label.textContent = active ? 'Tema em uso' : 'Selecionar tema';
  });
}
function resetPrefsVisual() {
  userPrefs = { ...PREF_DEFAULTS };
  savedPrefs = { ...PREF_DEFAULTS };
  applyPrefs(PREF_DEFAULTS);
}
async function loadPrefs() {
  try {
    return normalizePrefs(await api('/api/me/preferences'));
  } catch {
    return { ...PREF_DEFAULTS };
  }
}

function normalizeItemCode(value) {
  const raw = String(value ?? '').trim().toUpperCase();
  const compact = raw.replace(/[.\s]/g, '');
  return /^(?:\d{6}(?:[A-Z]|\/[A-Z])?|\d{5}[A-Z])$/.test(compact) && /^\d{2}\.\d{3}\.(?:\d[A-Z]?|\d\/[A-Z]|[A-Z])$/.test(raw) ? compact : raw;
}
function formatItemCode(value) {
  const code = normalizeItemCode(value);
  if (/^\d{6}[A-Z]?$/.test(code) || /^\d{6}\/[A-Z]$/.test(code)) return `${code.slice(0,2)}.${code.slice(2,5)}.${code.slice(5,6)}${code.slice(6)}`;
  if (/^\d{5}[A-Z]$/.test(code)) return `${code.slice(0,2)}.${code.slice(2,5)}.${code.slice(5)}`;
  return code;
}
function itemCodeMarkup(value, tone='') {
  return `<span class="item-code ${tone ? `item-code-${tone}` : ''}">${esc(formatItemCode(value))}</span>`;
}

function toast(message, type='success') {
  const node = document.createElement('div');
  node.className = `toast ${type}`;
  node.textContent = message;
  $('#toast-region').append(node);
  window.setTimeout(() => {
    if (!node.isConnected) return;
    const premiumMotion = document.documentElement.classList.contains('fx-motion') &&
      document.documentElement.dataset.anim !== 'off' &&
      !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!premiumMotion) { node.remove(); return; }
    node.classList.add('is-leaving');
    const remove = () => node.remove();
    node.addEventListener('animationend', event => { if (event.target === node) remove(); }, { once: true });
    window.setTimeout(remove, 240);
  }, 3260);
}
function badge(text, tone='') { return `<span class="badge ${tone ? `badge-${tone}` : ''}">${esc(text)}</span>`; }
function stateLabel(value) {
  return ({in_folder:'Na pasta',with_clicheria:'Fora da pasta',external:'Externo',unknown:'Sem conferência',available:'Disponível',damaged:'Danificado',discarded:'Descartado'})[value] || value || '—';
}
function itemMovementStateLabel(value) {
  return ({received:'Recebido',stored:'Guardado',glued:'Colado',in_machine:'Em máquina',unglued:'Descolado',other:'Outro'})[value] || 'Sem registro';
}
function availabilityBadge(value) { return value==='available'?badge('Disponível','green'):value==='damaged'?badge('Danificado','red'):value==='unverified'?badge('Aguardando conferência','amber'):value==='discarded'?badge('Descartado'):badge('Não confirmado'); }
function custodyBadge(value) { return value==='in_folder'?badge('Na pasta','blue'):value==='with_clicheria'?badge('Na Clicheria','amber'):value==='external'?badge('Externo','amber'):badge('Sem conferência'); }
function pageHeading(kicker, title, subtitle, actions='') {
  return `<div class="page-heading"><div><p class="eyebrow">${esc(kicker)}</p><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div><div class="heading-actions">${actions}</div></div>`;
}
function table(headers, rows, empty='Nenhum registro encontrado.') {
  const body = (rows && rows.trim()) ? rows : `<tr><td colspan="${headers.length}"><div class="empty-state"><div class="empty-icon">∅</div><div>${esc(empty)}</div></div></td></tr>`;
  return `<div class="panel table-panel"><div class="table-wrap"><table class="data-table"><thead><tr>${headers.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div></div>`;
}
function openModal(title, body, foot='') {
  if (modalFocusTrap) document.removeEventListener('focusin', modalFocusTrap, true);
  modalFocusReturn = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  const root = $('#modal-root');
  root.innerHTML = `<div class="modal-backdrop" data-close="true"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title" tabindex="-1"><div class="modal-head"><h2 id="modal-title">${title}</h2><button class="icon-btn" data-close="true" aria-label="Fechar">✕</button></div><div class="modal-body">${body}</div>${foot ? `<div class="modal-foot">${foot}</div>`:''}</section></div>`;
  const backdrop = $('.modal-backdrop', root);
  const dialog = $('.modal', backdrop);
  modalFocusTrap = event => {
    if (dialog.contains(event.target)) return;
    const first = dialog.querySelector('input:not([type="hidden"]):not([disabled]),select:not([disabled]),textarea:not([disabled]),button:not([disabled]),a[href]');
    (first || dialog).focus({ preventScroll: true });
  };
  document.addEventListener('focusin', modalFocusTrap, true);
  backdrop.addEventListener('click', event => {
    const target = event.target instanceof Element ? event.target : null;
    if (target === backdrop || target?.closest('[data-close]')) closeModal();
  });
  dialog.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); closeModal(); return; }
    if (event.key !== 'Tab') return;
    const focusable = [...dialog.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')]
      .filter(element => element.getClientRects().length > 0);
    if (!focusable.length) { event.preventDefault(); dialog.focus(); return; }
    const first = focusable[0], last = focusable[focusable.length - 1];
    if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault(); first.focus();
    }
  });
  requestAnimationFrame(() => {
    const first = dialog.querySelector('input:not([type="hidden"]):not([disabled]),select:not([disabled]),textarea:not([disabled]),button:not([disabled]),a[href]');
    (first || dialog).focus({ preventScroll: true });
  });
}

function externalLocationModal(code, current, onSaved) {
  openModal(`Local externo · ${esc(formatItemCode(code))}`,`
    <form id="external-location-form" class="form-stack">
      <div class="page-note">Defina onde fica a frente. Código do item e COBOL permanecem separados.</div>
      <label>Empresa externa
        <select name="external_location">
          <option value="" ${!current?'selected':''}>Sem local externo</option>
          <option value="Ethos" ${current==='Ethos'?'selected':''}>Ethos</option>
          <option value="KromiaLabel" ${current==='KromiaLabel'?'selected':''}>KromiaLabel</option>
        </select>
      </label>
    </form>`,
    `<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-external-location">Salvar local</button>`);
  $('#save-external-location').addEventListener('click',async event=>{
    const form=$('#external-location-form');
    if(!form.reportValidity())return;
    const button=event.currentTarget;
    button.disabled=true;
    try{
      const externalLocation=new FormData(form).get('external_location')||null;
      await patch(`/api/items/${encodeURIComponent(code)}/external-location`,{external_location:externalLocation});
      closeModal();
      toast(externalLocation?`Frente identificada em ${externalLocation}.`:'Local externo removido.');
      await onSaved?.();
    }catch(error){toast(error.message,'error');button.disabled=false}
  });
}

function editItemModal(item, onSaved) {
  const fields=[
    ['description','Descrição'],
    ['cut_code','COBOL'],
    ['print_code','Código de impressão'],
    ['gar','GAR'],
    ['client','Cliente'],
    ['supplier','Fornecedor'],
    ['previous_code','Código anterior'],
    ['project_code','Projeto'],
    ['item_type','Tipo do item'],
    ['source_status','Status DBFTP'],
    ['source_situation','Situação DBFTP'],
    ['machine_location','Máquina / equipamento interno'],
  ];
  const overrides=new Map((item.manual_overrides||[]).map(row=>[row.field,row]));
  const inputs=fields.map(([name,label])=>{
    const value=item[name]||'';
    const input=name==='description'
      ? `<textarea name="${name}" rows="2">${esc(value)}</textarea>`
      : `<input name="${name}" value="${esc(value)}" maxlength="${name==='cut_code'?40:200}">`;
    const override=overrides.get(name);
    const source=override?`<small class="muted">${override.source_tracked?'DBFTP original':'Valor manual'}: ${esc(override.source_value||'—')}</small>`:'';
    const revert=override?`<label class="inline-check"><input type="checkbox" name="clear_override" value="${name}"> ${override.source_tracked?'Restaurar este campo do DBFTP':'Remover valor manual'}</label>`:'';
    return `<label class="${name==='description'?'full':''}">${label}${input}${source}${revert}</label>`;
  }).join('');
  openModal(`Editar item · ${esc(formatItemCode(item.code))}`,`
    <form id="edit-item-form" class="form-grid">
      <div class="full page-note">Somente ADM pode corrigir estes dados. O código do item é imutável aqui; correções manuais são auditadas e preservadas na sincronização DBFTP.</div>
      ${inputs}
      <label class="full">Motivo da correção<textarea name="reason" rows="2" minlength="5" maxlength="500" required placeholder="Ex.: conferido na ficha técnica atualizada"></textarea></label>
    </form>`,
    `<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-item-correction">Salvar correção</button>`);
  $('#save-item-correction').addEventListener('click',async event=>{
    const form=$('#edit-item-form');
    if(!form.reportValidity())return;
    const formData=new FormData(form);
    const clearFields=formData.getAll('clear_override');
    const payload={reason:String(formData.get('reason')||'').trim(),clear_fields:clearFields};
    for(const [name] of fields){
      if(clearFields.includes(name))continue;
      const current=String(item[name]??'');
      let next=String(formData.get(name)??'').trim();
      if(name==='cut_code'&&next)next=normalizeItemCode(next);
      if(next!==current)payload[name]=next||null;
    }
    if(Object.keys(payload).length===2&&!clearFields.length)return toast('Nenhuma informação foi alterada.','error');
    const button=event.currentTarget;
    button.disabled=true;
    try{
      const result=await patch(`/api/items/${encodeURIComponent(item.code)}`,payload);
      closeModal();
      toast(`${result.updated_fields.length} campo(s) do item corrigido(s) e auditado(s).`);
      await onSaved?.();
    }catch(error){toast(error.message,'error');button.disabled=false}
  });
}

function showShortcutsModal(){
  openModal('Atalhos de teclado',`
    <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:12px">
      <div><kbd>/</kbd><span>Focar busca global</span></div>
      <div><kbd>Esc</kbd><span>Fechar modal / cancelar</span></div>
      <div><kbd>Enter</kbd><span>Executar busca / confirmar</span></div>
      <div><kbd>Alt+1</kbd><span>Dashboard</span></div>
      <div><kbd>Alt+2</kbd><span>Consulta</span></div>
      <div><kbd>Alt+3</kbd><span>Movimentações</span></div>
      <div><kbd>Alt+4</kbd><span>Pastas</span></div>
      <div><kbd>Alt+5</kbd><span>Placas</span></div>
      <div><kbd>Alt+6</kbd><span>Aproveitamentos</span></div>
      <div><kbd>Alt+7</kbd><span>Histórico</span></div>
      <div><kbd>Alt+8</kbd><span>Localizador</span></div>
      <div><kbd>Alt+9</kbd><span>Cadastro (ADM)</span></div>
      <div><kbd>Alt+0</kbd><span>Painel ADM</span></div>
    </div>
    <p class="muted" style="margin-top:12px">A navegação por teclado melhora a velocidade operacional.</p>
  `);
}
function closeModal() {
  const root = $('#modal-root');
  const backdrop = root.firstElementChild;
  const returnFocus = modalFocusReturn;
  modalFocusReturn = null;
  if (modalFocusTrap) document.removeEventListener('focusin', modalFocusTrap, true);
  modalFocusTrap = null;
  if (!backdrop) return;
  const premiumMotion = document.documentElement.classList.contains('fx-motion') &&
    document.documentElement.dataset.anim !== 'off' &&
    !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!premiumMotion) {
    root.innerHTML = '';
  } else if (!backdrop.classList.contains('is-closing')) {
    backdrop.classList.add('is-closing');
    backdrop.setAttribute('aria-hidden', 'true');
    const remove = () => { if (backdrop.parentNode === root) backdrop.remove(); };
    backdrop.addEventListener('animationend', event => { if (event.target === backdrop) remove(); }, { once: true });
    window.setTimeout(remove, 220);
  }
  if (returnFocus?.isConnected) requestAnimationFrame(() => returnFocus.focus({ preventScroll: true }));
}

function prepareContentEntrance(content) {
  const root = document.documentElement;
  if (!root.classList.contains('fx-motion') || root.dataset.anim === 'off' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const selectors = [
    '.page-heading', '.dashboard-lookup', '.dashboard-inventory-strip > div',
    '.dashboard-state-panel', '.dashboard-activity', '.stats-grid > .stat-card',
    '.folder-grid > .folder-card', '.task-list > .task-card',
    '.admin-action-grid > .admin-action-card', '.tg-grid > .tg-card', '.table-panel'
  ].join(',');
  const elements = [...content.querySelectorAll(selectors)];
  elements.forEach((element, index) => {
    element.classList.add('ccn-motion-arrive');
    element.style.setProperty('--ccn-motion-delay', `${Math.min(index, 8) * 38}ms`);
  });
  content.classList.add('view-enter');
}

function setContent(html) {
  const content = $('#content');
  content.classList.remove('view-enter');
  content.innerHTML = html;
  prepareContentEntrance(content);
  if (content.classList.contains('view-enter')) void content.offsetWidth;
}

function updateNavIndicator(animate = true) {
  const sidebar = $('#sidebar');
  const active = $('.nav-item.active', sidebar);
  if (!sidebar) return;
  const motionEnabled = document.documentElement.classList.contains('fx-motion') &&
    document.documentElement.dataset.anim !== 'off' &&
    !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!motionEnabled) {
    sidebar.classList.remove('has-nav-indicator');
    $('#nav-active-marker', sidebar)?.remove();
    return;
  }
  if (!active) return;
  sidebar.classList.add('has-nav-indicator');
  let marker = $('#nav-active-marker', sidebar);
  if (!marker) {
    marker = document.createElement('span');
    marker.id = 'nav-active-marker';
    marker.className = 'nav-active-marker';
    marker.setAttribute('aria-hidden', 'true');
    sidebar.append(marker);
  }
  if (!animate) marker.classList.add('is-static');
  else marker.classList.remove('is-static');
  const sidebarRect = sidebar.getBoundingClientRect();
  const activeRect = active.getBoundingClientRect();
  const y = Math.round(activeRect.top - sidebarRect.top + sidebar.scrollTop + 9);
  const height = Math.max(18, Math.round(activeRect.height - 18));
  if (!marker.dataset.ready) {
    marker.classList.add('is-static');
    marker.style.height = `${height}px`;
    marker.style.transform = `translate3d(0,${y}px,0)`;
    marker.offsetHeight;
    marker.classList.remove('is-static');
    marker.dataset.ready = 'true';
  } else {
    marker.style.height = `${height}px`;
    marker.style.transform = `translate3d(0,${y}px,0)`;
  }
}

function resetMainScroll() {
  // The application can be scrolled by the document or by a nested flex area,
  // depending on viewport/browser layout. Reset every possible main scroller
  // only when the user changes views; filters and pagination keep their place.
  const targets = [
    document.scrollingElement,
    document.documentElement,
    document.body,
    $('.main-area'),
    $('#content')
  ];
  for (const target of targets) {
    if (!target) continue;
    target.scrollTop = 0;
    target.scrollLeft = 0;
  }
  if (typeof window.scrollTo === 'function') window.scrollTo(0, 0);
}

function setActive(view) {
  const viewChanged = currentView !== view;
  currentView = view;
  if (viewChanged) {
    resetMainScroll();
    // Run once after the browser has applied the new view layout as well;
    // this prevents scroll anchoring from retaining the previous page offset.
    requestAnimationFrame(() => requestAnimationFrame(resetMainScroll));
  }
  document.body.classList.toggle('view-dashboard', view === 'dashboard');
  const navView = ['admin','users','integrations','reviews','audit'].includes(view) ? 'admin' : view === 'item-detail' ? 'relationships' : view;
  $$('.nav-item').forEach(node => node.classList.toggle('active', node.dataset.view === navView));
  const labels = {dashboard:'INÍCIO',admin:'PAINEL ADM',search:'PESQUISA GERAL',consult:'CONSULTA',relationships:'APROVEITAMENTOS','item-detail':'FICHA DO ITEM',register:'CADASTRO',locator:'LOCALIZADOR',folders:'PASTAS E JOGOS',plates:'PLACAS FÍSICAS',movements:'MOVIMENTAÇÕES',history:'HISTÓRICO',users:'USUÁRIOS',integrations:'SINCRONIZAÇÃO DBFTP',audit:'AUDITORIA',reviews:'PENDÊNCIAS',appearance:'APARÊNCIA'};
  $('#crumb').textContent = labels[view] || 'PAINEL';
  $('#sidebar').classList.remove('open');
  requestAnimationFrame(() => updateNavIndicator(true));
}
async function renderDashboard(){
  setActive('dashboard');
  const d = await api('/api/dashboard');
  const t = d.totals || {};
  const states=t.item_states||{};
  const movementStateLabels={received:'Recebido',stored:'Guardado',glued:'Colado',in_machine:'Em máquina',unglued:'Descolado',other:'Outro'};
  const stateRows=Object.entries(movementStateLabels).map(([key,label])=>`<div class="state-cell"><span>${label}</span><strong>${Number(states[key]||0).toLocaleString('pt-BR')}</strong></div>`).join('');
  const recentItems=(d.recent_item_movements||[]).map(event=>`<tr><td><button class="code-link" data-dashboard-item="${esc(event.item_code)}">${esc(formatItemCode(event.item_code))}</button></td><td>${itemMovementStateLabel(event.new_state)}</td><td>${esc(event.folder_address||'—')}</td><td>${esc(event.op_number||'—')}</td><td>${fmtDate(event.created_at)}</td><td>${esc(event.actor||'—')}</td></tr>`).join('');
  const recentPlates=(d.recent_movements||[]).map(m=>`<tr><td>${fmtDate(m.created_at)}</td><td><span class="mono">${esc(m.plate_code||'—')}</span></td><td>${esc(m.event_type||m.action||'—')}</td><td>${esc(m.op_number||'—')}</td><td>${esc(m.actor||'—')}</td></tr>`).join('');
  const alerts=[];
  if(Number(t.unverified_plates||0))alerts.push(`${Number(t.unverified_plates).toLocaleString('pt-BR')} placas aguardam conferência física`);
  if(Number(t.review_plates||0))alerts.push(`${Number(t.review_plates).toLocaleString('pt-BR')} placas em revisão técnica`);
  if(Number(t.open_defects||0))alerts.push(`${Number(t.open_defects).toLocaleString('pt-BR')} danos em aberto`);
  const alertMarkup=alerts.length?`<div class="dashboard-alert"><strong>Pendências de conferência</strong><span>${alerts.map(esc).join(' · ')}</span><button class="btn btn-secondary btn-small" data-go="reviews">Abrir revisões</button></div>`:'';

  setContent(`<div class="dashboard-page">
    <section class="dashboard-lookup">
      <div class="dashboard-lookup-copy"><span class="eyebrow">PP PRINT · CONTROLE OPERACIONAL</span><h1>Localize pelo código do item</h1><p>Pesquise também por COBOL, impressão, GAR ou pasta.</p></div>
      <form id="dashboard-search-form" class="dashboard-search-form"><label class="visually-hidden" for="dashboard-item-search">Código do item, COBOL, impressão, GAR ou pasta</label><span aria-hidden="true">⌕</span><input id="dashboard-item-search" name="q" type="search" autocomplete="off" placeholder="Código do item, COBOL, impressão, GAR ou pasta"><button class="btn btn-primary" type="submit">Localizar item</button></form>
      <div class="dashboard-search-examples"><span>Digite o que você conhece</span><span class="muted">Código do item · COBOL · impressão · GAR · pasta</span><span>Enter para pesquisar</span></div>
    </section>
    <section class="dashboard-inventory-strip" aria-label="Resumo do cadastro">
      <div><span>Códigos do item ativos</span><strong>${Number(t.items||0).toLocaleString('pt-BR')}</strong></div>
      <div><span>COBOLs cadastrados</span><strong>${Number(t.cobols||0).toLocaleString('pt-BR')}</strong></div>
      <div><span>Pastas ativas</span><strong>${Number(t.folders||0).toLocaleString('pt-BR')}</strong></div>
      <div><span>Placas físicas ativas</span><strong>${Number(t.plates||0).toLocaleString('pt-BR')}</strong></div>
      ${currentUser?.role==='admin'?'<button class="btn btn-secondary btn-small" data-go="register">Cadastrar</button>':''}
    </section>
    <section class="dashboard-state-panel">
      <div class="dashboard-section-heading"><div><span class="eyebrow">SITUAÇÃO ATUAL DOS ITENS</span><h2>Estados registrados</h2></div><span class="muted">Itens sem movimentação não entram nestas contagens.</span></div>
      <div class="dashboard-state-strip">${stateRows}</div>
    </section>
    ${alertMarkup}
    <div class="dashboard-activity-grid">
      <section class="dashboard-activity"><div class="dashboard-section-heading"><div><span class="eyebrow">RASTREABILIDADE POR ITEM</span><h2>Movimentações recentes</h2></div><button class="text-link" data-go="history">Histórico por item</button></div>
        ${recentItems?table(['ITEM','SITUAÇÃO','PASTA / LOCAL','OP','DATA / HORA','OPERADOR'],recentItems,'Nenhuma movimentação de item registrada.'):table(['ITEM','SITUAÇÃO','PASTA / LOCAL','OP','DATA / HORA','OPERADOR'],'','Nenhuma movimentação de item registrada.')}
      </section>
      <section class="dashboard-activity"><div class="dashboard-section-heading"><div><span class="eyebrow">CONTROLE COMPLEMENTAR</span><h2>Movimentações de placas</h2></div><button class="text-link" data-go="plates">Abrir placas</button></div>
        ${recentPlates?table(['DATA / HORA','PLACA','MOVIMENTO','OP','OPERADOR'],recentPlates,'Nenhuma movimentação de placa registrada.'):table(['DATA / HORA','PLACA','MOVIMENTO','OP','OPERADOR'],'','Nenhuma movimentação de placa registrada.')}
        <div class="dashboard-plate-summary"><span>${Number(t.available||0).toLocaleString('pt-BR')} disponíveis</span><span>${Number(t.in_folder||0).toLocaleString('pt-BR')} na pasta</span><span>${Number(t.with_clicheria||0).toLocaleString('pt-BR')} na Clicheria</span><span>${Number(t.damaged||0).toLocaleString('pt-BR')} danificadas</span></div>
      </section>
    </div>
    <div class="home-note"><span class="note-icon">i</span><span><strong>Conferência:</strong> endereço cadastrado não confirma automaticamente a existência física de uma placa.</span><button class="text-link" data-go="folders">Explorar pastas →</button></div>
  </div>`);
  $('#dashboard-search-form').addEventListener('submit',event=>{event.preventDefault();const query=$('#dashboard-item-search').value.trim();if(query)renderConsult(query)});
  $$('[data-dashboard-item]').forEach(button=>button.addEventListener('click',()=>renderItemDetails(button.dataset.dashboardItem,'movement')));
}
async function renderAdminCenter(){
  setActive('admin');setContent('<div class="page-loading">Carregando configurações administrativas…</div>');
  const [folderSeq, plateSeq, dbftpImports, clichesImports, issues, reviews] = await Promise.all([
    api('/api/admin/sequence/folder'),
    api('/api/admin/sequence/plate'),
    api('/api/admin/imports?source_kind=dbftp&limit=1'),
    api('/api/admin/imports?source_kind=cliches&limit=1'),
    api('/api/admin/import-issues?limit=1&resolved=false'),
    api('/api/admin/reviews?limit=1&offset=0')
  ]);
  const latestDbftp = dbftpImports.imports?.[0];
  const latestCliches = clichesImports.imports?.[0];
  const cards = [
    ['Sincronização DBFTP','Importe dados ou gere uma cópia atualizada.','integrations','Abrir sincronização','⇄'],
    ['Usuários e acessos','Crie contas e defina o perfil ADM ou Operador.','users','Gerenciar acessos','☰'],
    ['Revisões pendentes',`${Number(issues.total||0).toLocaleString('pt-BR')} pendência(s) de origem e ${Number(reviews.total||0).toLocaleString('pt-BR')} placa(s) aguardando conferência.`,'reviews','Revisar pendências','⚑'],
    ['Auditoria','Consulte alterações, importações e autorizações.','audit','Abrir auditoria','▤']
  ];
  const cardHtml = cards.map(([title,desc,view,action,icon])=>`<button class="admin-action-card" data-go="${view}"><span class="admin-action-icon">${icon}</span><span class="admin-action-title">${title}</span><span class="admin-action-desc">${desc}</span><span class="admin-action-link">${action} -></span></button>`).join('');
  setContent(`${pageHeading('CONTROLE E GOVERNANÇA','Painel ADM','Acesso, base de dados e regras do sistema.')}
    <div class="admin-action-grid">${cardHtml}</div>
    <section class="panel settings-panel"><div class="panel-head"><div><h2>Configurações operacionais</h2><p>Parâmetros que afetam o cadastro e a sincronização.</p></div>${badge('AUTOMÁTICO','green')}</div>
      <div class="settings-row"><div><strong>Próxima pasta</strong><span>Contador persistente; endereços históricos e pastas inativas reservam seus números sem empurrar a sequência pelo maior valor isolado.</span></div><div class="setting-value"><strong>${folderSeq.configured?Number(folderSeq.next_value).toLocaleString('pt-BR'):'Não configurada'}</strong><small>${folderSeq.configured?'Contador persistente atual: '+Number(folderSeq.counter_value).toLocaleString('pt-BR'):'Defina a sequência antes de cadastrar pastas.'}</small></div></div>
       <div class="settings-row"><div><strong>Última importação DBFTP</strong><span>${latestDbftp?`${esc(latestDbftp.filename)} · ${fmtDate(latestDbftp.created_at)}`:'Nenhuma importação DBFTP registrada.'}</span></div><div class="setting-value">${latestDbftp?badge(`${Number(latestDbftp.conflict_count||0)} pendências`,latestDbftp.conflict_count?'amber':'green'):badge('Aguardando carga')}</div></div>
       <div class="settings-row"><div><strong>Sequência de Cliches.xlsx</strong><span>${latestCliches?`${esc(latestCliches.filename)} · ${fmtDate(latestCliches.created_at)}`:'A sequência numérica ainda não foi inicializada pela planilha Cliches.xlsx.'}</span></div><div class="setting-value">${latestCliches?badge(plateSeq.configured?'Contador ativo':'Sem NÚMERO numérico',plateSeq.configured?'green':'amber'):badge('Aguardando carga')}</div></div>
      <div class="settings-row"><div><strong>Autorização de sincronização</strong><span>Prévia, comparação e confirmação ADM antes de atualizar qualquer lado.</span></div><div class="setting-value">${badge('Obrigatória','blue')}</div></div>
    </section>
    <section class="panel" style="margin-top:16px">    <div class="panel-head"><div><h2>Contadores de sequência</h2><p>Confira o último número usado antes de ajustar. Justificativa obrigatória.</p></div>${badge('ADM','amber')}</div>
      <div class="panel-body">
        <div class="form-grid" style="margin-bottom:16px">
          <div class="form-field"><label>Próxima pasta (atual: ${folderSeq.configured?Number(folderSeq.next_value).toLocaleString('pt-BR'):'não configurada'})<input id="folder_next" name="folder_next" type="number" min="1" placeholder="${folderSeq.configured?'Avançar contador':'Definir primeira sequência'}"></label></div>
          <div class="form-field full"><label>Justificativa<input id="folder_reason" name="folder_reason" placeholder="Descreva a justificativa para auditoria"></label></div>
        </div>
        <div class="form-actions"><button class="btn btn-secondary" id="adjust-folder-seq">Ajustar sequência de pastas</button></div>
        <div class="divider"></div>
        <div class="form-grid" style="margin-top:16px">
          <div class="form-field"><label>Próximo NÚMERO de Cliches.xlsx (atual: ${plateSeq.configured?Number(plateSeq.next_value).toLocaleString('pt-BR'):'não inicializado'})<input id="plate_next" name="plate_next" type="number" min="1" placeholder="Novo valor" ${plateSeq.configured?'':'disabled'}></label></div>
          <div class="form-field full"><label>Justificativa<input id="plate_reason" name="plate_reason" placeholder="Descreva a justificativa para auditoria" ${plateSeq.configured?'':'disabled'}></label></div>
        </div>
        <div class="form-actions"><button class="btn btn-secondary" id="adjust-plate-seq" ${plateSeq.configured?'':'disabled'}>Ajustar próximo NÚMERO</button>${plateSeq.configured?'':'<button class="btn btn-primary" data-go="integrations">Importar Cliches.xlsx</button>'}</div>
        <div class="page-note" style="margin-top:12px">A sequência de pastas não retrocede e respeita números registrados ou preservados no histórico. O NÚMERO de Cliches.xlsx só é configurado por essa importação; ele é diferente da identidade pontuada cadastrada para uma placa física.</div>
      </div>
    </section>`);
  $('#adjust-folder-seq').addEventListener('click',async()=>{
    const next=Number($('#folder_next')?.value||0);
    const reason=$('#folder_reason')?.value?.trim()||'';
    if(!next||!reason)return toast('Informe o novo valor e a justificativa.','error');
    openModal('Confirmar ajuste da sequência de pastas',`<div class="page-note warning-note">Este ajuste será registrado na auditoria e define o próximo número sugerido para novas pastas.</div><dl class="sequence-confirm-list"><div><dt>Contador atual</dt><dd>${folderSeq.configured?Number(folderSeq.counter_value).toLocaleString('pt-BR'):'Não configurado'}</dd></div><div><dt>Novo próximo número</dt><dd>${next.toLocaleString('pt-BR')}</dd></div><div><dt>Justificativa</dt><dd>${esc(reason)}</dd></div></dl>`,`<button class="btn btn-secondary" data-close="true">Voltar</button><button class="btn btn-primary" id="confirm-folder-seq">Confirmar ajuste</button>`);
    $('#confirm-folder-seq').addEventListener('click',async()=>{try{const r=await post('/api/admin/sequence/folder/adjust',{next_value:next,reason});closeModal();const oldValue=r.old_next_value==null?'sem configuração':Number(r.old_next_value).toLocaleString('pt-BR');toast('Sequência de pastas ajustada: '+oldValue+' → '+Number(r.new_next_value).toLocaleString('pt-BR')+'.');renderAdminCenter()}catch(e){toast(e.message,'error')}});
  });
  $('#adjust-plate-seq').addEventListener('click',async()=>{
    const next=Number($('#plate_next')?.value||0);
    const reason=$('#plate_reason')?.value?.trim()||'';
    if(!next||!reason)return toast('Informe o novo valor e a justificativa.','error');
    openModal('Confirmar ajuste do NÚMERO de Cliches.xlsx',`<div class="page-note warning-note">A alteração define a próxima reserva numérica da planilha importada. A identidade da ficha física não altera este contador.</div><dl class="sequence-confirm-list"><div><dt>Contador atual</dt><dd>${Number(plateSeq.next_value).toLocaleString('pt-BR')}</dd></div><div><dt>Novo próximo NÚMERO</dt><dd>${next.toLocaleString('pt-BR')}</dd></div><div><dt>Justificativa</dt><dd>${esc(reason)}</dd></div></dl>`,`<button class="btn btn-secondary" data-close="true">Voltar</button><button class="btn btn-primary" id="confirm-plate-seq">Confirmar ajuste</button>`);
    $('#confirm-plate-seq').addEventListener('click',async()=>{try{const r=await post('/api/admin/sequence/plate/adjust',{next_value:next,reason});closeModal();toast('Próximo NÚMERO ajustado: '+Number(r.old_next_value).toLocaleString('pt-BR')+' → '+Number(r.new_next_value).toLocaleString('pt-BR')+'.');renderAdminCenter()}catch(e){toast(e.message,'error')}});
  });
}async function loadFolders(q='', limit=50, offset=0){ const d=await api(`/api/folders?q=${encodeURIComponent(q)}&limit=${limit}&offset=${offset}`); folderCache=d.folders; return d; }
async function loadPlates(q='', availability='', folderId=null, limit=100, offset=0){ const params=new URLSearchParams({q,limit:String(limit),offset:String(offset)}); if(availability)params.set('availability',availability); if(folderId!==null)params.set('folder_id',String(folderId)); const d=await api('/api/plates?'+params.toString()); plateCache=d.plates; plateTotal=d.total; return d.plates; }
async function renderFolders(q='',offset=0){
  currentFolderId = null;
  setActive('folders'); setContent('<div class="page-loading">Consultando pastas…</div>'); const result=await loadFolders(q,50,offset); const folders=result.folders; const total=result.total;
  const actions=currentUser.role==='admin'?`<button class="btn btn-primary" id="new-folder-btn">＋ Cadastrar</button>`:'';
  const cards=folders.map(f=>`<article class="folder-card" data-folder="${f.id}"><div class="folder-card-top"><div><div class="folder-number">Pasta ${f.sequence_number}</div><div class="folder-address">Armário ${esc(f.cabinet)} · Gaveta ${esc(f.drawer)}</div></div>${badge(`${f.plate_count} placas`,'blue')} ${f.physical_verified?badge('Endereço confirmado','green'):badge('Endereço importado · revisar','amber')}</div><div class="folder-codes">${f.codes.map(c=>`<span class="code-pill">${esc(formatItemCode(c.code))}</span>`).join('')}</div><div class="folder-card-foot"><span>${f.available_count} disponíveis · ${f.damaged_count} danificadas</span><strong>ABRIR -></strong></div></article>`).join('');
  const pager=`<div class="panel" style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px;margin-top:14px"><span class="muted">${total?offset+1:0}–${Math.min(offset+folders.length,total)} de ${total} pastas</span><div class="table-actions"><button class="btn btn-secondary btn-small" id="folders-prev" ${offset<=0?'disabled':''}>Anterior</button><button class="btn btn-secondary btn-small" id="folders-next" ${offset+50>=total?'disabled':''}>Próxima</button></div></div>`;
  setContent(`${pageHeading('ESTOQUE FÍSICO','Pastas e jogos','Cada pasta é um jogo físico; vários códigos podem identificá-lo.',actions)}<div class="toolbar"><div class="toolbar-left"><div class="searchbar"><span>⌕</span><input id="folder-search" placeholder="Buscar por pasta, endereço ou código…" value="${esc(q)}"></div></div><div class="toolbar-right"><span class="muted">${total} pastas encontradas</span></div></div><div class="folder-grid">${cards || '<div class="panel empty-state">Nenhuma pasta cadastrada.</div>'}</div>${pager}`);
  $('#folder-search').addEventListener('input',e=>{const v=e.target.value; clearTimeout(window._ft);window._ft=setTimeout(()=>renderFolders(v,0),250)});
  $('#new-folder-btn')?.addEventListener('click',newFolderModal);
  $('#folders-prev')?.addEventListener('click',()=>renderFolders(q,Math.max(0,offset-50)));
  $('#folders-next')?.addEventListener('click',()=>renderFolders(q,offset+50));
  $$('.folder-card').forEach(el=>el.addEventListener('click',()=>renderFolderDetail(Number(el.dataset.folder))));
}
async function renderFolderDetail(id){
  let f; try { f=await api(`/api/folders/${id}`); } catch { toast('Pasta não encontrada.','error'); return renderFolders(); }
  currentFolderId = f.id;
  const plates=await loadPlates('', '', id, 500, 0);
  const rows=plates.map(p=>`<tr><td><span class="mono">${esc(p.plate_code)}</span><span class="subtext">${esc(p.pantone||'Sem Pantone')}</span></td><td>${esc(p.color)}</td><td>${p.items.map(i=>{
      const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(i.item_code||i.code))}</span>`;
      const cutDisplay = i.cut_code
        ? `<span class="subtext">COBOL: ${esc(formatItemCode(i.cut_code))}</span>`
        : '';
      return `${codeDisplay}${cutDisplay ? '<br>'+cutDisplay : ''}`;
    }).join(' ')}</td><td>${custodyBadge(p.custody)}</td><td>${availabilityBadge(p.availability)}</td><td><div class="table-actions">${currentUser.role==='admin'&&!p.physical_verified&&!p.review_required?`<button class="btn btn-primary btn-small" data-confirm-physical="${p.id}">Conferir físico</button>`:''}${currentUser.role==='admin'&&p.availability==='damaged'?`<button class="btn btn-secondary btn-small" data-replace="${p.id}">Substituir</button>`:''}</div></td></tr>`).join('');
  const actions=`<button class="btn btn-secondary" data-go="folders">← Pastas</button><button class="btn btn-secondary" id="print-folder-identifiers" ${f.codes.length?'':'disabled'}>Imprimir identificadores</button>${currentUser.role==='admin'?`<button class="btn btn-secondary" id="edit-folder-btn">Editar endereço</button><button class="btn btn-secondary" id="resolve-folder-items-btn">Incluir códigos relacionados</button><button class="btn btn-primary" id="add-plate-btn">＋ Associar placa</button>`:''}`;
  setActive('folders');
  const codeList = f.codes.map(c => {
    const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(c.item_code||c.code))}</span>`;
    const cutDisplay = c.cut_code && c.cut_code !== c.code
      ? `<span class="subtext">COBOL: ${esc(formatItemCode(c.cut_code))}</span>`
      : '';
    const sideBadge=c.side==='frente'?badge('FRENTE','blue'):c.side==='verso'?badge('VERSO','amber'):'';
    const locationBadge=c.external_location?badge(`Frente externa · ${c.external_location}`,'amber'):'';
    const codeActions=`<div class="table-actions"><button class="btn btn-secondary btn-small" data-print-code="${esc(c.code)}">Imprimir</button>${currentUser.role==='admin'&&c.side==='frente'?`<button class="btn btn-secondary btn-small" data-external-code="${esc(c.code)}" data-external-current="${esc(c.external_location||'')}">${c.external_location?'Alterar local':'Local externo'}</button>`:''}</div>`;
    const operationalLocation=c.machine_location?`PP Print · ${c.machine_location} · ${c.display_location}`:c.display_location;
    return `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">${codeDisplay}${sideBadge}${cutDisplay ? ' '+cutDisplay : ''}<span class="muted">${esc(operationalLocation)}</span>${locationBadge}${codeActions}</div>`;
  }).join('') || '<span class="muted">Nenhum código vinculado</span>';
  const technicalPlateRows=(f.technical_plates||[]).map(p=>{
    const linkedCodes=(p.used_by_codes||[]).map(code=>formatItemCode(code)).join(', ');
    const location=p.physical_verified
      ? esc(p.folder_address||p.game_folder_address||p.external_partner||'Conferida; local não informado')
      : '<span class="badge badge-amber">Vínculo técnico · não conferida fisicamente</span>';
    return `<tr><td><span class="mono">${esc(p.plate_code)}</span></td><td>${esc(p.color||'Cor pendente')}</td><td>${esc(linkedCodes)}</td><td>${location}</td></tr>`;
  }).join('');
  const technicalPlateSection=`<section class="panel" style="margin-top:14px"><div class="panel-head"><div><h2>Placas técnicas usadas pelos códigos</h2><p>Uso compartilhado no cadastro técnico; não confirma que a placa está fisicamente nesta pasta.</p></div>${badge(`${(f.technical_plates||[]).length} placa(s)`,'blue')}</div>${table(['IDENTIFICAÇÃO TÉCNICA','COR','CÓDIGOS QUE USAM','SITUAÇÃO FÍSICA'],technicalPlateRows,'Nenhuma placa técnica vinculada aos códigos desta pasta.')}</section>`;
  setContent(`${pageHeading('ESTOQUE FÍSICO / PASTA '+f.sequence_number,`Pasta ${f.sequence_number}`,`Endereço ${f.address}. Códigos vinculados a este jogo.`,actions)}<div class="stats-grid"><div class="stat-card"><div class="stat-top">Placas no jogo<span class="stat-icon">▧</span></div><div class="stat-value">${plates.length}</div></div><div class="stat-card good"><div class="stat-top">Disponíveis<span class="stat-icon">check</span></div><div class="stat-value">${plates.filter(p=>p.is_available).length}</div></div><div class="stat-card alert"><div class="stat-top">Danificadas<span class="stat-icon">!</span></div><div class="stat-value">${plates.filter(p=>p.availability==='damaged').length}</div></div><div class="stat-card"><div class="stat-top">Fora da pasta<span class="stat-icon">⇄</span></div><div class="stat-value">${plates.filter(p=>p.custody==='with_clicheria').length}</div></div></div><section class="panel"><div class="panel-head"><div><h2>Identificadores do jogo</h2><p>Os códigos não duplicam placas físicas.</p></div></div><div class="panel-body">${codeList}<div class="divider"></div><div class="info-row"><span>Endereço da pasta</span><strong>${esc(f.address)}</strong></div>  <div class="info-row"><span>Conferência do endereço</span><strong>${f.physical_verified?badge('Confirmado','green'):badge('Importado · aguarda ADM','amber')}</strong>${currentUser.role==='admin'&&!f.physical_verified?`<button class="btn btn-primary btn-small" id="confirm-folder-physical-btn" style="margin-left:8px">Confirmar endereço fisicamente</button>`:''}</div><div class="info-row"><span>Observações</span><strong>${esc(f.notes||'—')}</strong></div></div></section>${technicalPlateSection}<div style="height:14px"></div>${table(['PLACA','COR','CÓDIGOS VINCULADOS','LOCALIZAÇÃO','DISPONIBILIDADE','AÇÕES'],rows,'Esta pasta ainda não possui placas cadastradas.')}`);
  $('#add-plate-btn')?.addEventListener('click',()=>addPlateModal(f));
  $('#edit-folder-btn')?.addEventListener('click',()=>editFolderModal(f));
  $('#print-folder-identifiers')?.addEventListener('click',()=>printLocalizers(f.codes.map(code=>code.code)));
  $$('[data-print-code]').forEach(button=>button.addEventListener('click',()=>printLocalizers([button.dataset.printCode])));
  $$('[data-external-code]').forEach(button=>button.addEventListener('click',()=>externalLocationModal(
    button.dataset.externalCode,
    button.dataset.externalCurrent,
    ()=>renderFolderDetail(f.id),
  )));
  $('#resolve-folder-items-btn')?.addEventListener('click',async event=>{
    const button=event.currentTarget;
    button.disabled=true;
    try{
      const result=await post(`/api/folders/${f.id}/items/batch`,{codes:f.codes.map(code=>code.code)});
      toast(result.inserted_count?`${result.inserted_count} código(s) relacionado(s) incluído(s).`:'Não há novos códigos relacionados.');
      await renderFolderDetail(f.id);
    }catch(error){toast(error.message,'error');button.disabled=false}
  });
  $$('[data-replace]').forEach(b=>b.addEventListener('click',()=>replacePlate(Number(b.dataset.replace))));
  $$('[data-confirm-physical]').forEach(b=>b.addEventListener('click',()=>confirmPhysical(Number(b.dataset.confirmPhysical))));
  $('#confirm-folder-physical-btn')?.addEventListener('click',async()=>{
    const justification=prompt('Justificativa para conferência física do endereço (mínimo 5 caracteres):');
    if(!justification||justification.trim().length<5){toast('Justificativa deve ter pelo menos 5 caracteres.','error');return}
    try{
      await post(`/api/admin/folders/${f.id}/confirm-physical`,{justification:justification.trim()});
      toast('Endereço da pasta confirmado fisicamente.');
      await renderFolderDetail(f.id);
    }catch(error){toast(error.message,'error')}
  });
}
function newFolderModal(){
  openModal('Cadastrar pasta',`
    <form id="folder-form" class="form-grid">
      <label>Número da pasta<input name="sequence_number" type="number" min="1" step="1" required>
        <small class="muted" id="folder-sequence-help">Carregando sugestão automática…</small>
      </label>
      <label>Armário<input name="cabinet" required maxlength="20" placeholder="D"></label>
      <label>Gaveta<input name="drawer" required maxlength="20" placeholder="4"></label>
      <label class="full">Códigos do item e COBOL<input name="item_codes" required placeholder="Códigos do item e COBOL do mesmo jogo"><small class="muted">Separe por vírgula; associe somente códigos do mesmo jogo.</small></label>
      <label class="full">Observações<textarea name="notes" placeholder="Opcional"></textarea></label>
      <div class="full page-note">Sugestão automática editável. Números usados ou reservados não podem ser reutilizados.</div>
    </form>`,
    `<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-folder">Cadastrar</button>`);
  let suggestedSequence=null;
  api('/api/admin/sequence/folder').then(data=>{
    const input=$('#folder-form [name=sequence_number]');
    if(data.configured){
      suggestedSequence=Number(data.next_value);
      input.value=suggestedSequence;
      $('#folder-sequence-help').textContent='Sugestão automática; você pode informar outro número disponível.';
    }else{
      $('#folder-sequence-help').textContent='Contador não configurado. Informe o número manualmente; o próximo será calculado a partir dele.';
    }
  }).catch(error=>{
    $('#folder-sequence-help').textContent='Sugestão indisponível. Informe o número manualmente.';
    toast(error.message,'error');
  });
  $('#save-folder').addEventListener('click',async()=>{
    const form=$('#folder-form');
    if(!form.reportValidity())return;
    const fd=new FormData(form);
    const sequenceNumber=Number(fd.get('sequence_number'));
    const payload={
      cabinet:fd.get('cabinet'),drawer:fd.get('drawer'),
      item_codes:fd.get('item_codes').split(',').map(s=>normalizeItemCode(s)).filter(Boolean),
      notes:fd.get('notes')||null,
    };
    if(sequenceNumber!==suggestedSequence)payload.sequence_number=sequenceNumber;
    try{
      const result=await post('/api/folders',payload);
      closeModal();
      toast('Pasta ' + result.sequence_number + ' cadastrada.');
      renderFolderDetail(result.id);
    }catch(error){toast(error.message,'error')}
  });
}
function editFolderModal(folder){
  openModal(`Editar endereço · Pasta ${folder.sequence_number}`,`<form id="edit-folder-form" class="form-grid"><label>Armário<input name="cabinet" required value="${esc(folder.cabinet)}"></label><label>Gaveta<input name="drawer" required value="${esc(folder.drawer)}"></label><label class="full">Observações<textarea name="notes">${esc(folder.notes||'')}</textarea></label><div class="full page-note">O novo endereço será registrado no histórico das placas vinculadas; os anteriores serão preservados.</div></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-folder-address">Salvar endereço</button>`);
  $('#save-folder-address').addEventListener('click',async()=>{const f=$('#edit-folder-form');if(!f.reportValidity())return;const fd=new FormData(f);try{await patch(`/api/folders/${folder.id}`,{cabinet:fd.get('cabinet'),drawer:fd.get('drawer'),notes:fd.get('notes')||null});closeModal();toast('Endereço da pasta atualizado.');renderFolderDetail(folder.id)}catch(e){toast(e.message,'error')}});
}
function addPlateModal(folder){
  openModal(`Associar placa à pasta ${folder.sequence_number}`,`<form id="plate-form" class="form-grid"><label>Identificação física<input name="plate_code" required placeholder="Identificação física da placa"></label><label>Cor<input name="color" required placeholder="Preto, Azul…"></label><label>Pantone<input name="pantone" placeholder="Opcional"></label><label>Posição técnica<input name="position" type="number" value="1" min="0"></label><label class="full">Códigos que usam esta mesma placa<input name="item_codes" required value="" placeholder="200100, 200100A"><small class="muted">Informe somente os códigos que usam esta placa específica. O compartilhamento pode ser parcial.</small></label><div class="full page-note">Se a mesma identificação já existir com a mesma cor, o sistema reutilizará a placa física e criará apenas os vínculos que faltam. Cor divergente ou pasta conflitante bloqueia a operação.</div></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-plate">Salvar placa</button>`);
  $('#save-plate').addEventListener('click',async()=>{const form=$('#plate-form');if(!form.reportValidity())return;const fd=new FormData(form);try{await post(`/api/folders/${folder.id}/plates`,{folder_id:folder.id,plate_code:fd.get('plate_code'),color:fd.get('color'),pantone:fd.get('pantone')||null,position:Number(fd.get('position')),item_codes:fd.get('item_codes').split(',').map(s=>normalizeItemCode(s)).filter(Boolean)});closeModal();toast('Placa vinculada ao jogo.');renderFolderDetail(folder.id);}catch(e){toast(e.message,'error')}});
}
async function renderPlates(q='',availability='',offset=0){
  plateListState = { q, availability, offset };
  currentFolderId = null;
  setActive('plates'); setContent('<div class="page-loading">Carregando catálogo físico…</div>'); const plates=await loadPlates(q,availability,null,100,offset); const total=plateTotal;
  const rows=plates.map(p=>`<tr><td><span class="mono">${esc(p.plate_code)}</span><span class="subtext">${esc(p.version_root)} ${p.review_required?'<b class="badge badge-amber">Revisar</b>':''}</span></td><td>${esc(p.color)}<span class="subtext">${esc(p.pantone||'Sem Pantone')}</span></td><td>${p.items.map(i=>`<span class="code-pill">${esc(formatItemCode(i.code))}</span>`).join(' ')||'—'}</td><td>${p.physical_verified?esc(p.folder_address||p.external_partner||'—'):(p.game_folder_address?`${esc(p.game_folder_address)}<span class="subtext">Referência importada · não conferido</span>`:p.external_partner?`${esc(p.external_partner)}<span class="subtext">Aguardando conferência</span>`:'<span class="muted">Local não conferido</span>')}</td><td>${custodyBadge(p.custody)}</td><td>${availabilityBadge(p.availability)}</td><td><div class="table-actions">${currentUser.role==='admin'&&!p.physical_verified&&!p.review_required?`<button class="btn btn-primary btn-small" data-confirm-physical="${p.id}">Conferir físico</button>`:''}${p.availability==='available'&&p.physical_verified?`<button class="btn btn-danger btn-small" data-damage="${p.id}">Registrar dano</button>`:p.availability==='damaged'&&currentUser.role==='admin'?`<button class="btn btn-secondary btn-small" data-replace="${p.id}">Substituir</button>`:''}<button class="btn btn-secondary btn-small" data-history="${p.id}">Histórico</button></div></td></tr>`).join('');
  const pager=`<div class="panel" style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px;margin-top:14px"><span class="muted">${total?offset+1:0}–${Math.min(offset+plates.length,total)} de ${total} placas</span><div class="table-actions"><button class="btn btn-secondary btn-small" id="plates-prev" ${offset<=0?'disabled':''}>Anterior</button><button class="btn btn-secondary btn-small" id="plates-next" ${offset+100>=total?'disabled':''}>Próxima</button></div></div>`;
  setContent(`${pageHeading('ESTOQUE FÍSICO','Placas','Uma identificação física única pode atender vários códigos, sem duplicar o estoque.')}<div class="toolbar"><div class="toolbar-left"><div class="searchbar"><span>⌕</span><input id="plate-search" placeholder="Número, cor ou Pantone…" value="${esc(q)}"></div><select id="availability-filter" class="select"><option value="">Todas as condições</option><option value="available">Disponíveis</option><option value="damaged">Danificadas</option><option value="unverified">Aguardando conferência</option><option value="discarded">Descartadas</option></select></div><div class="toolbar-right"><span class="muted">${total} placas encontradas</span></div></div>${table(['IDENTIFICAÇÃO / VERSÃO','COR / PANTONE','CÓDIGOS QUE UTILIZAM','PASTA / ENDEREÇO','CUSTÓDIA','CONDIÇÃO','AÇÕES'],rows,'Nenhuma placa encontrada.')}${pager}`);
  $('#availability-filter').value=availability;
  $('#plate-search').addEventListener('input',e=>{clearTimeout(window._pt);const v=e.target.value;window._pt=setTimeout(()=>renderPlates(v,availability,0),250)});
  $('#availability-filter').addEventListener('change',e=>renderPlates($('#plate-search').value,e.target.value,0));
  $('#plates-prev')?.addEventListener('click',()=>renderPlates(q,availability,Math.max(0,offset-100)));
  $('#plates-next')?.addEventListener('click',()=>renderPlates(q,availability,offset+100));
  wirePlateActions();
}
function refreshAfterPlateAction(fallbackFolderId=null){
  if (currentView === 'folders' && (currentFolderId || fallbackFolderId)) {
    return renderFolderDetail(currentFolderId || fallbackFolderId);
  }
  return renderPlates(plateListState.q, plateListState.availability, plateListState.offset);
}

function wirePlateActions(){
  $$('[data-damage]').forEach(b=>b.addEventListener('click',()=>damageModal(Number(b.dataset.damage))));
  $$('[data-replace]').forEach(b=>b.addEventListener('click',()=>replacePlate(Number(b.dataset.replace))));
  $$('[data-history]').forEach(b=>b.addEventListener('click',()=>showPlateHistory(Number(b.dataset.history))));
  $$('[data-confirm-physical]').forEach(b=>b.addEventListener('click',()=>confirmPhysical(Number(b.dataset.confirmPhysical))));
}

async function confirmPhysical(id){
  let p=plateCache.find(x=>x.id===id);
  if(!p){const d=await api('/api/plates?limit=500');p=d.plates.find(x=>x.id===id);}
  if(!p)return toast('Placa não encontrada na lista atual.','error');
  if(p.review_required)return toast('Resolva primeiro a pendência técnica da placa.','error');
  const foldersResult=await loadFolders('',100,0);
  let folderRows=foldersResult.folders;
  if(p.folder_id&&!folderRows.some(f=>f.id===p.folder_id)){
    try{const existing=await api(`/api/folders/${p.folder_id}`);folderRows=[existing,...folderRows]}catch{}
  }
  const optionMarkup=rows=>rows.map(f=>`<option value="${f.id}">${esc(f.address)} · ${f.codes.map(c=>esc(formatItemCode(c.code))).join(', ')}</option>`).join('');
  const defaultCustody=p.custody==='external'?'external':p.custody==='with_clicheria'?'with_clicheria':'in_folder';
  const sourcePartners=[...new Set((p.items||[]).map(i=>i.external_location).filter(Boolean))];
  const suggestedExternalPartner=p.external_partner||(sourcePartners.length===1?sourcePartners[0]:'Ethos');
  openModal(`Conferir existência física · ${esc(p.plate_code)}`,`<form id="physical-form" class="form-stack"><div class="page-note">Esta placa veio do cadastro técnico, mas ainda não foi confirmada fisicamente. Confira a placa real e informe onde ela está agora. Só depois desta confirmação ela passa a contar como disponível.</div><label>Local físico atual<select name="custody"><option value="in_folder" ${defaultCustody==='in_folder'?'selected':''}>Guardada na pasta</option><option value="with_clicheria" ${defaultCustody==='with_clicheria'?'selected':''}>Fora da pasta / Clicheria</option><option value="external" ${defaultCustody==='external'?'selected':''}>Empresa externa</option></select></label><div id="physical-folder-wrap"><label>Buscar pasta por número, endereço ou código<input id="physical-folder-search" placeholder="Digite parte do número da pasta ou código"></label><label>Pasta conferida<select name="folder_id" required><option value="">Selecione uma pasta</option>${optionMarkup(folderRows)}</select></label></div><label id="physical-partner-wrap">Empresa externa<select name="external_partner"><option value="Ethos" ${suggestedExternalPartner==='Ethos'?'selected':''}>Ethos</option><option value="KromiaLabel" ${suggestedExternalPartner==='KromiaLabel'?'selected':''}>KromiaLabel</option></select></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-physical">Confirmar placa</button>`);
  const folderSelect=$('#physical-form [name=folder_id]');
  if(p.folder_id&&folderRows.some(f=>f.id===p.folder_id))folderSelect.value=String(p.folder_id);
  $('#physical-folder-search').addEventListener('input',e=>{
    const term=e.target.value.trim();clearTimeout(window._physicalFolderSearch);
    window._physicalFolderSearch=setTimeout(async()=>{
      try{
        const result=await api(`/api/folders?q=${encodeURIComponent(term)}&limit=100&offset=0`);
        const selected=folderSelect.value;
        folderSelect.innerHTML='<option value="">Selecione uma pasta</option>'+optionMarkup(result.folders);
        if(result.folders.some(f=>String(f.id)===selected))folderSelect.value=selected;
      }catch(err){toast(`Falha ao buscar pastas: ${err.message}`,'error')}
    },250);
  });
  const syncFields=()=>{const custody=$('#physical-form [name=custody]').value;$('#physical-folder-wrap').classList.toggle('hidden',custody==='external');$('#physical-form [name=folder_id]').required=custody!=='external';$('#physical-partner-wrap').classList.toggle('hidden',custody!=='external');};
  $('#physical-form [name=custody]').addEventListener('change',syncFields);syncFields();
  $('#save-physical').addEventListener('click',async()=>{const form=$('#physical-form');if(!form.reportValidity())return;const fd=new FormData(form);const payload={custody:fd.get('custody')};if(payload.custody!=='external'){const fid=Number(fd.get('folder_id')||p.folder_id);if(fid)payload.folder_id=fid;}if(payload.custody==='external')payload.external_partner=fd.get('external_partner');try{await post(`/api/admin/plates/${id}/confirm-physical`,payload);closeModal();toast('Existência física e localização confirmadas.','success');await refreshAfterPlateAction(p.folder_id)}catch(e){toast(e.message,'error')}});
}

function damageModal(id){
  openModal('Registrar placa danificada',`<form id="damage-form" class="form-stack"><div class="page-note">A placa ficará indisponível para utilização. Sua localização/custódia atual não será alterada.</div><label>Descrição do dano<textarea name="description" required minlength="5" placeholder="Descreva o dano observado…"></textarea></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-danger" id="save-damage">Confirmar dano</button>`);
  $('#save-damage').addEventListener('click',async()=>{const f=$('#damage-form');if(!f.reportValidity())return;try{await post(`/api/plates/${id}/damage`,{description:new FormData(f).get('description')});closeModal();toast('Placa marcada como danificada.','success');await refreshAfterPlateAction()}catch(e){toast(e.message,'error')}});
}
async function replacePlate(id){
  const p=plateCache.find(x=>x.id===id); if(!p)return;
  openModal('Substituir versão física',`<div class="page-note"><b>Antes de registrar:</b> a ficha técnica do item já deve ter sido atualizada com a nova identificação e enviada à gravadora. Use esta ação somente quando a placa nova tiver retornado e sido conferida. A versão antiga será descartada no estoque ativo, permanecerá no histórico e todos os vínculos dos códigos serão transferidos para a nova placa, que ocupará o mesmo lugar físico.</div><form id="replace-form" class="form-stack" style="margin-top:14px"><label>Nova identificação<input name="new_plate_code" value="${esc(nextClientVersion(p.plate_code))}" required></label><label>Observação<textarea name="notes" placeholder="Ex.: placa regravada e conferida"></textarea></label></form><div class="info-row"><span>Versão anterior</span><strong class="mono">${esc(p.plate_code)}</strong></div>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="confirm-replace">Registrar substituição</button>`);
  $('#confirm-replace').addEventListener('click',async()=>{const f=$('#replace-form');if(!f.reportValidity())return;const fd=new FormData(f);try{const d=await post(`/api/plates/${id}/replace`,{new_plate_code:fd.get('new_plate_code'),notes:fd.get('notes')||null});closeModal();toast(d.old.plate_code + ' substituída por ' + d.new.plate_code + '.');await refreshAfterPlateAction(p.folder_id)}catch(e){toast(e.message,'error')}});
}
function nextClientVersion(code){const a=code.split('.');if(a.length>=2&&/^\d+$/.test(a.at(-1))){a[a.length-1]=String(Number(a.at(-1))+1).padStart(a.at(-1).length,'0');return a.join('.')}return code+'.02'}
async function showPlateHistory(id){const p=plateCache.find(x=>x.id===id);const h=await api(`/api/plates/${id}/history`);const versions=h.versions.map(v=>`<div class="info-row"><span>Regravação · ${fmtDate(v.created_at)}</span><strong class="mono">${esc(v.old_code)} -> ${esc(v.new_code)}</strong></div><p class="muted">${esc(v.notes||'Substituição registrada')} · ${esc(v.actor)}</p>`).join('');const defects=h.defects.map(d=>`<div class="info-row"><span>Dano · ${fmtDate(d.created_at)}</span><strong>${esc(d.status==='open'?'Em aberto':'Resolvido')}</strong></div><p class="muted">${esc(d.description)} ${d.resolution_note?`· ${esc(d.resolution_note)}`:''}</p>`).join('');const movements=h.movements.map(m=>`<div class="info-row"><span>${fmtDate(m.created_at)}</span><strong>${esc(stateLabel(m.from))} -> ${esc(stateLabel(m.to))}</strong></div><p class="muted">${esc(m.note||m.event_type)}</p>`).join('');openModal(`Histórico · ${esc(p?.plate_code||h.plate_code||'Placa')}`,`${versions}${defects}${movements||'<div class="empty-state">Sem movimentações registradas.</div>'}`);}
async function renderMovements(){
  setActive('movements');setContent('<div class="page-loading">Preparando movimentações…</div>');
  const initial = await loadFolders('', 200, 0);
  const folders = initial.folders;
  const folderOptions = items => items.map(f=>`<option value="${f.id}">${esc(f.address)} · ${f.codes.map(c=>esc(formatItemCode(c.code))).join(', ')}</option>`).join('');
  
  setContent(`${pageHeading('PRODUÇÃO / CLICHERIA','Movimentações','Retire ou devolva placas; selecione todas ou apenas as necessárias.')}<div class="split-layout">
    <section class="panel"><div class="panel-head"><div><h2>Registrar movimentação</h2><p>Identifique o item e registre a OP junto ao movimento.</p></div></div>
      <div class="panel-body">
        <form id="movement-form" class="form-stack">
          <div class="form-field"><label>Buscar item, COBOL ou pasta<input id="movement-folder-search" type="search" placeholder="Código do item, COBOL, pasta, armário ou gaveta"></label><small class="muted">A busca consulta todos os itens cadastrados, não apenas as pastas carregadas inicialmente.</small></div>
          <div class="form-field"><label>Pasta / jogo<select name="folder_id" required><option value="">Selecione a pasta</option>${folderOptions(folders)}</select></label></div>
          <div class="form-grid"><div class="form-field"><label>Operação<select name="action" id="movement-action"><option value="withdrawal">Retirada da pasta → Clicheria</option><option value="return">Retorno → pasta</option></select></label></div>
          <div class="form-field"><label>OP (opcional)<input name="op_number" maxlength="40" placeholder="Número da ordem de produção"></label></div></div>
          <div class="form-field"><label>Modo de seleção<select name="selection_mode" id="selection-mode"><option value="all">Tudo de uma vez (padrão)</option><option value="selected">Selecionar placas específicas</option></select></label></div>
          <div id="plate-selection" class="hidden"></div>
          <div class="form-field"><label>Observação (opcional)<textarea name="notes" placeholder="Informação adicional sobre a movimentação…"></textarea></label></div>
          <button class="btn btn-primary btn-wide" type="submit">Confirmar movimentação <span>→</span></button>
        </form>
        <div class="page-note">A movimentação muda apenas a custódia: dentro da pasta ou sob responsabilidade da Clicheria. A disponibilidade continua igual, exceto quando a placa é registrada como danificada.</div>
      </div>
    </section>
    <aside class="panel side-info">
      <h3>Regras da operação</h3>
      <div class="info-row"><span>Retirada padrão</span><strong>Todas as placas elegíveis da pasta</strong></div>
      <div class="info-row"><span>Retirada excepcional</span><strong>Seleção individual</strong></div>
      <div class="info-row"><span>Retorno</span><strong>Mesma lógica da retirada</strong></div>
      <div class="info-row"><span>OP</span><strong>Registrada no lote de movimentação</strong></div>
      <div class="info-row"><span>Disponibilidade</span><strong>Não muda ao movimentar</strong></div>
    </aside>
  </div>`);
  
  const select = $('#movement-form [name=folder_id]');
  const searchInput = $('#movement-folder-search');
  const modeSelect = $('#selection-mode');
  const actionSelect = $('#movement-action');
  const plateSelectionDiv = $('#plate-selection');
  
  let folderSearchTimer;
  let folderSearchRequest = 0;
  searchInput.addEventListener('input',()=>{
    clearTimeout(folderSearchTimer);
    folderSearchTimer=setTimeout(async()=>{
      const request=++folderSearchRequest;
      const term=searchInput.value.trim();
      try{
        const result=term?await loadFolders(term,200,0):initial;
        if(request!==folderSearchRequest)return;
        const previous=select.value;
        select.innerHTML=`<option value="">Selecione a pasta</option>${folderOptions(result.folders)}`;
        if(result.folders.some(folder=>String(folder.id)===previous)){
          select.value=previous;
        }else if(term.length>=6&&result.folders.length===1){
          select.value=String(result.folders[0].id);
        }
        select.dispatchEvent(new Event('change'));
      }catch(err){toast(err.message,'error')}
    },220);
  });
  
  const updatePlateSelection=async()=>{
    const folderId = select.value;
    if(!folderId){plateSelectionDiv.innerHTML='';plateSelectionDiv.classList.add('hidden');return;}
    if(modeSelect.value==='selected'){
      try{
      const plates = await loadPlates('','',folderId,300,0);
      const eligibleCustody=actionSelect.value==='withdrawal'?'in_folder':'with_clicheria';
      const eligible = plates.filter(p=>p.is_available && p.custody===eligibleCustody);
      plateSelectionDiv.innerHTML = `<div class="form-field"><label>Placas para movimentar</label><div style="max-height:240px;overflow:auto;border:1px solid var(--border);border-radius:var(--radius);padding:8px">${eligible.map(p=>`<label style="display:flex;align-items:center;gap:8px;padding:4px 8px;border-radius:4px;cursor:pointer" onmouseover="this.style.background='var(--bg-hover)'" onmouseout="this.style.background='transparent'"><input type="checkbox" name="plate_ids" value="${p.id}"> <span class="mono">${esc(p.plate_code)}</span> <span style="color:var(--text-muted)">${esc(p.color)}</span> <span style="color:var(--text-muted)">${esc(p.folder_address||'—')}</span></label>`).join('')||'<span class="muted">Nenhuma placa elegível na pasta.</span>'}</div></div>`;
      plateSelectionDiv.classList.remove('hidden');
      }catch(err){toast(err.message,'error')}
    }else{
      plateSelectionDiv.innerHTML='';plateSelectionDiv.classList.add('hidden');
    }
  };
  modeSelect.addEventListener('change',updatePlateSelection);
  actionSelect.addEventListener('change',updatePlateSelection);
  
  select.addEventListener('change',updatePlateSelection);
  
  $('#movement-form').addEventListener('submit',async e=>{
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    const action = fd.get('action');
    const folderId = Number(fd.get('folder_id'));
    const selectionMode = fd.get('selection_mode');
    const opNumber = String(fd.get('op_number')||'').trim()||null;
    const notes = fd.get('notes') || null;
    const plateIds = selectionMode==='selected' ? Array.from(fd.getAll('plate_ids')).map(Number) : [];
    
    const btn = form.querySelector('button[type=submit]');
    btn.disabled = true; btn.textContent = 'Processando…';
    
    try{
      const result=await post('/api/operations/batch',{folder_id:folderId,action,op_number:opNumber,selection_mode:selectionMode,plate_ids:plateIds,notes});
      toast(`Movimentação ${result.op_number?`da OP ${result.op_number} `:''}registrada.`,'success');
      form.reset();
      plateSelectionDiv.innerHTML='';plateSelectionDiv.classList.add('hidden');
      modeSelect.value='all';
      select.innerHTML=`<option value="">Selecione a pasta</option>${folderOptions(folders)}`;
      searchInput.value='';
    }catch(err){
      toast(err.message,'error');
    }finally{
      btn.disabled = false; btn.innerHTML = 'Confirmar movimentação <span>→</span>';
    }
  });
}
async function renderHistory(query=''){
  setActive('history');
  const search=String(query||'').trim();
  const plateHistoryButton='<button class="btn btn-secondary btn-small" data-history-mode="plates">Histórico de placas</button>';
  setContent(`${pageHeading('RASTREABILIDADE','Histórico por item','Consulte situação, pasta, OP e operador pelo código do item, COBOL, GAR ou impressão.',plateHistoryButton)}<form id="item-history-form" class="item-history-search panel"><label for="item-history-query">Código do item, COBOL, impressão, GAR ou pasta</label><div class="searchbar searchbar-primary"><span aria-hidden="true">⌕</span><input id="item-history-query" type="search" value="${esc(search)}" placeholder="Código do item, COBOL, impressão, GAR ou pasta" autocomplete="off"><button class="btn btn-primary" type="submit">Consultar histórico</button></div></form><div id="item-history-results"><div class="empty-state"><div class="empty-icon">◷</div><div>Pesquise um item para consultar sua movimentação operacional.</div></div></div>`);
  $('#item-history-form').addEventListener('submit',event=>{event.preventDefault();loadItemHistory($('#item-history-query').value)});
  $('[data-history-mode="plates"]').addEventListener('click',renderPlateHistory);
  if(search)await loadItemHistory(search);
}
async function loadItemHistory(query){
  const search=String(query||'').trim();
  const results=$('#item-history-results');
  if(!search){results.innerHTML='<div class="page-note">Informe um código de item ou outro identificador para pesquisar.</div>';return}
  results.innerHTML='<div class="page-loading">Consultando itens e movimentações…</div>';
  try{
    const found=await api(`/api/items?q=${encodeURIComponent(search)}&limit=25`);
    if(!found.items.length){results.innerHTML='<div class="empty-state"><div class="empty-icon">∅</div><div>Nenhum item encontrado para esta pesquisa.</div></div>';return}
    const histories=await Promise.all(found.items.map(async item=>({
      item,
      history:await api(`/api/items/${encodeURIComponent(item.code)}/movements?limit=100`)
    })));
    const events=histories.flatMap(({item,history})=>history.events.map(event=>({...event,display_code:item.code})))
      .sort((a,b)=>new Date(b.created_at).getTime()-new Date(a.created_at).getTime());
    const rows=events.map(event=>`<tr><td>${itemCodeMarkup(event.display_code)}</td><td>${fmtDate(event.created_at)}</td><td>${esc(itemMovementStateLabel(event.previous_state))} → ${esc(itemMovementStateLabel(event.new_state))}</td><td>${esc(event.folder_address||event.location||'—')}</td><td>${esc(event.op_number||'—')}</td><td>${esc(event.actor||'—')}</td><td>${esc(event.notes||'—')}</td></tr>`).join('');
    const totalLabel=found.total>found.items.length?`${found.items.length} de ${found.total} itens encontrados`:`${found.total} item(ns) encontrado(s)`;
    results.innerHTML=`<div class="results-meta"><span><strong>${events.length.toLocaleString('pt-BR')}</strong> movimentação(ões) · ${totalLabel}</span></div>${table(['CÓDIGO DO ITEM','DATA / HORA','SITUAÇÃO','PASTA / LOCALIZAÇÃO','OP','OPERADOR','OBSERVAÇÃO'],rows,'Nenhuma movimentação operacional registrada para os itens encontrados.')}`;
  }catch(error){
    results.innerHTML=`<div class="page-note warning-note">Não foi possível carregar o histórico: ${esc(error.message)}</div>`;
  }
}
async function renderPlateHistory(){
  setActive('history');
  setContent('<div class="page-loading">Carregando histórico de placas…</div>');
  const d=await api('/api/history?limit=300');
  const rows=d.events.map(e=>`<tr><td>${fmtDate(e.created_at)}</td><td><span class="mono">${esc(e.plate_code)}</span></td><td>${e.event_type==='address_change'?'Alteração de endereço':stateLabel(e.from)+' -> '+stateLabel(e.to)}</td><td>${esc(e.op_number||'—')}</td><td>${esc(e.actor)}</td><td>${esc(e.note||'—')}</td><td>${e.batch_id}</td></tr>`).join('');
  const itemHistoryButton='<button class="btn btn-secondary btn-small" data-history-mode="items">Histórico por item</button>';
  setContent(`${pageHeading('RASTREABILIDADE COMPLEMENTAR','Histórico de placas','Registro cronológico da custódia física, movimentações e eventos das placas.',itemHistoryButton)}${table(['DATA / HORA','PLACA','MOVIMENTO','OP','RESPONSÁVEL','OBSERVAÇÃO','LOTE'],rows,'Nenhuma movimentação de placa registrada.')}`);
  $('[data-history-mode="items"]').addEventListener('click',()=>renderHistory());
}
async function renderSearch(q=''){
  setActive('search');
  setContent(`${pageHeading('PESQUISA DE ITENS','Pesquisa geral','Busque por código do item, COBOL, placa, descrição ou localização.')}<div class="toolbar"><div class="searchbar searchbar-primary searchbar-large" style="flex:1"><span>⌕</span><input id="global-search" placeholder="Código do item, COBOL, placa, descrição ou localização" value="${esc(q)}" autofocus></div></div><div id="search-results"><div class="empty-state"><div class="empty-icon">⌕</div><div>Digite pelo menos 2 caracteres para pesquisar.</div><div class="muted" style="margin-top:8px">Dica: pressione <kbd>/</kbd> a qualquer momento para focar a busca.</div></div></div>`);
  
  const input = $('#global-search');
  input.addEventListener('input',e=>{const v=e.target.value;clearTimeout(window._st);window._st=setTimeout(()=>doSearch(v),200)});
  if(q) doSearch(q);
  
  // Global hotkey: "/" to focus search
  document.addEventListener('keydown', e => {
    if(e.key === '/' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA' && e.target.tagName !== 'SELECT'){
      e.preventDefault(); input.focus();
    }
    // Alt+number navigation
    if(e.altKey && e.key >= '1' && e.key <= '9'){
      e.preventDefault();
      const views = ['dashboard','consult','movements','folders','plates','relationships','history','locator','register','admin'];
      const idx = parseInt(e.key) - 1;
      if(idx < views.length) navigate(views[idx]);
    }
    if(e.altKey && e.key === '0'){
      e.preventDefault();
      navigate('admin');
    }
  }, true);
}
async function doSearch(q){
  if(!q || q.trim().length < 2){
    $('#search-results').innerHTML = '<div class="empty-state"><div class="empty-icon">⌕</div><div>Digite pelo menos 2 caracteres.</div></div>';
    return;
  }
  
  try{
    const [items, plates, folderResult] = await Promise.all([
      api('/api/items?q=' + encodeURIComponent(q) + '&limit=100'),
      loadPlates(q, '', null, 100, 0),
      loadFolders(q, 100, 0)
    ]);
    
    const ir = items.items.map(i => {
      const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(i.item_code||i.code))}</span>`;
      const cutDisplay = i.cut_code
        ? `<span class="code-pill">COBOL: ${esc(formatItemCode(i.cut_code))}</span>`
        : `<span class="muted">—</span>`;
      return `<tr>
        <td>${codeDisplay}<span class="subtext">${esc(i.side||'')}</span></td>
        <td>${esc(i.description||'—')}</td>
        <td>${cutDisplay}</td>
        <td>${esc(i.previous_code||'—')}</td>
        <td>${esc(i.print_code||'—')}</td>
        <td>${esc(i.gar||'—')}</td>
        <td>${esc(i.display_location||i.external_location||'Sem localização')}</td>
        <td><div class="table-actions"><button class="btn btn-secondary btn-small" data-open-item="${esc(i.code)}">Detalhes</button><button class="btn btn-ghost btn-small" data-copy-code="${esc(i.code)}" title="Copiar código">📋</button></div></td>
      </tr>`;
    }).join('');
    
    const pr = plates.map(p => `<tr>
      <td class="mono">${esc(p.plate_code)}</td>
      <td>${esc(p.color)}</td>
      <td>${p.items.map(i => esc(formatItemCode(i.code))).join(', ') || '—'}</td>
      <td>${esc(p.folder_address || p.external_partner || '—')}</td>
      <td>${availabilityBadge(p.availability)}</td>
      <td><div class="table-actions"><button class="btn btn-secondary btn-small" data-history="${p.id}">Histórico</button></div></td>
    </tr>`).join('');
    
    const fr = folderResult.folders.map(f => `<tr>
      <td><span class="mono">${f.sequence_number}</span></td>
      <td>${esc(f.address)}</td>
      <td>${f.codes.map(c => esc(formatItemCode(c.code))).join(', ')}</td>
      <td>${f.plate_count}</td>
      <td><div class="table-actions"><button class="btn btn-secondary btn-small" data-open-folder="${f.id}">Abrir</button><button class="btn btn-ghost btn-small" data-print-folder="${esc(f.codes.map(c=>c.code).join(','))}" title="Imprimir identificadores dos códigos desta pasta">🖨</button></div></td>
    </tr>`).join('');
    
    const resultsHtml = `<div style="margin-bottom:12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <span class="muted">${items.total.toLocaleString('pt-BR')} códigos · ${plates.length} placas · ${folderResult.total.toLocaleString('pt-BR')} pastas</span>
      <div style="display:flex;gap:4px">
        <button class="btn btn-ghost btn-small" data-filter="items" style="border:1px solid var(--border)">Códigos</button>
        <button class="btn btn-ghost btn-small" data-filter="plates" style="border:1px solid var(--border)">Placas</button>
        <button class="btn btn-ghost btn-small" data-filter="folders" style="border:1px solid var(--border)">Pastas</button>
      </div>
    </div>
    <div class="search-section panel" data-section="items"><div class="panel-head"><div><h2>Itens</h2><p>${items.total.toLocaleString('pt-BR')} resultado(s)</p></div></div>${table(['CÓDIGO DO ITEM','DESCRIÇÃO','COBOL','CÓDIGO ANTERIOR','CÓDIGO DE IMPRESSÃO','GAR','LOCALIZAÇÃO','DETALHES'], ir, 'Nenhum código encontrado.')}</div>
    <div class="search-section panel" data-section="plates"><div class="panel-head"><div><h2>Placas físicas</h2><p>${plates.length} exibida(s)</p></div></div>${table(['IDENTIFICAÇÃO','COR','CÓDIGOS VINCULADOS','LOCALIZAÇÃO','CONDIÇÃO','AÇÕES'], pr, 'Nenhuma placa encontrada.')}</div>
    <div class="search-section panel" data-section="folders"><div class="panel-head"><div><h2>Pastas e jogos</h2><p>${folderResult.total.toLocaleString('pt-BR')} resultado(s)</p></div></div>${table(['PASTA','ENDEREÇO','CÓDIGOS','PLACAS','AÇÕES'], fr, 'Nenhuma pasta encontrada.')}</div>`;
    
    $('#search-results').innerHTML = resultsHtml;
    
    // Filter tabs
    $$('[data-filter]').forEach(btn=>{
      btn.addEventListener('click',()=>{
        const section = btn.dataset.filter;
        $$('[data-section]').forEach(s=>s.style.display=s.dataset.section===section?'':'none');
        $$('[data-filter]').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
      });
    });
    
    // Action buttons
    $$('[data-open-item]').forEach(b=>b.addEventListener('click',()=>renderItemDetails(b.dataset.openItem)));
    $$('[data-open-folder]').forEach(b=>b.addEventListener('click',()=>renderFolderDetail(Number(b.dataset.openFolder))));
    $$('[data-copy-code]').forEach(b=>{b.addEventListener('click',()=>{navigator.clipboard.writeText(b.dataset.copyCode);toast('Código copiado');})});
    $$('[data-print-folder]').forEach(b=>{b.addEventListener('click',()=>printLocalizers(b.dataset.printFolder.split(',').filter(Boolean)));});
    $$('[data-history]').forEach(b=>b.addEventListener('click',()=>showPlateHistory(Number(b.dataset.history))));
    
  }catch(e){
    $('#search-results').innerHTML = `<div class="page-note" style="color:var(--red)">${esc(e.message)}</div>`;
    toast(e.message,'error');
  }
}
async function renderRegister(seedCode=''){
  if(currentUser?.role!=='admin'){
    setActive('register');
    setContent(`${pageHeading('ACESSO RESTRITO','Cadastro','Somente ADM pode cadastrar ou alterar endereços.')}`);
    return;
  }
  setActive('register');
  setContent('<div class="page-loading">Preparando cadastro de localização…</div>');
  const [seq, folders] = await Promise.all([
    api('/api/admin/sequence/folder'),
    api('/api/folders?limit=200&offset=0')
  ]);
  const suggestedSequence=seq.configured?Number(seq.next_value):null;
  seedCode=normalizeItemCode(seedCode);
  registerSeedCode='';
  const folderOptions = folders.folders.map(f=>`<option value="${f.id}">${esc(f.sequence_number)} · Armário ${esc(f.cabinet)} · Gaveta ${esc(f.drawer)} · ${f.codes.length} código(s)</option>`).join('');
  setContent(`${pageHeading('CADASTRO DE ENDEREÇOS','Cadastro','Vincule códigos do item a uma pasta física ou ajuste um endereço.')}
    <div class="split-layout register-layout">
    <section class="panel"><div class="panel-head"><div><h2>Pasta e códigos</h2><p>Cadastre uma pasta, vincule códigos ou ajuste um endereço.</p></div>${badge('ADM','blue')}</div>
      <div class="panel-body"><form id="location-register-form" class="form-stack">
        <label>O que deseja fazer?
          <select name="mode" id="location-mode"><option value="create">Cadastrar</option><option value="add">Vincular códigos</option><option value="edit">Editar endereço</option></select>
        </label>
        <div id="location-codes-field"><label>Código(s) do item no DBFTP<input name="codes" id="location-codes" required value="${esc(seedCode)}" placeholder="Código do item ou COBOL, conforme exibido no DBFTP"><small class="muted">Separe por vírgula, ponto e vírgula ou quebra de linha. Pares frente/verso e códigos com as mesmas placas serão associados.</small></label><div id="location-code-preview" class="page-note hidden" aria-live="polite"></div></div>
        <div id="location-create-fields" class="form-grid"><label>Número da pasta<input name="sequence_number" type="number" min="1" step="1" value="${seq.configured?seq.next_value:''}" required><small class="muted">${seq.configured?'Sugestão automática editável. Números usados ou reservados não podem ser reutilizados.':'Contador não configurado: informe o número manualmente para inicializar a sequência.'}</small></label><label>Armário<input name="cabinet" maxlength="20" required placeholder="D"></label><label>Gaveta<input name="drawer" maxlength="20" required placeholder="4"></label><label class="full">Observações<textarea name="notes" placeholder="Opcional"></textarea></label></div>
        <div id="location-target-fields" class="form-stack hidden"><label>Localizar pasta pelo número, armário ou gaveta<input id="target-folder-search" placeholder="Digite o número da pasta ou o armário"></label><label>Pasta de destino<select name="folder_id" id="target-folder-id"><option value="">Selecione uma pasta</option>${folderOptions}</select></label><small class="muted">A lista inicial mostra até 200 pastas recentes. Use a busca acima para localizar outras.</small></div>
        <div id="location-edit-fields" class="form-grid hidden"><label>Armário atualizado<input name="edit_cabinet" maxlength="20" placeholder="D"></label><label>Gaveta atualizada<input name="edit_drawer" maxlength="20" placeholder="4"></label><label class="full">Observações<textarea name="edit_notes" placeholder="Opcional"></textarea></label></div>
        <div class="page-note" id="location-mode-note">Pares confirmados e conjuntos completos de placas são vinculados. Vínculos parciais não misturam jogos nem confirmam presença física.</div>
        <div class="form-actions"><button class="btn btn-primary" type="submit" id="save-location">Cadastrar</button><button class="btn btn-secondary" type="button" id="go-consult">Consultar</button></div>
      </form></div>
    </section>
    <section class="panel register-guidance"><div class="panel-head"><div><h2>Endereço e códigos</h2><p>Uma pasta representa um jogo físico; vários códigos podem identificá-lo.</p></div></div><div class="panel-body"><div class="info-row"><span>Endereço</span><strong>Sequencial · Armário · Gaveta</strong></div><div class="info-row"><span>Código do item / sufixo A</span><strong>Frente / verso quando o par é confirmado</strong></div><div class="info-row"><span>Ethos / KromiaLabel</span><strong>Local externo controlado no cadastro do código</strong></div><div class="info-row"><span>Placas físicas</span><strong>Exigem conferência própria</strong></div></div></section></div>`);

  const mode=$('#location-mode');
  const codesField=$('#location-codes-field');
  const createFields=$('#location-create-fields');
  const targetFields=$('#location-target-fields');
  const editFields=$('#location-edit-fields');
  const note=$('#location-mode-note');
  const submit=$('#save-location');
  const codeInput=$('#location-codes');
  const codePreview=$('#location-code-preview');
  let codePreviewRequest=0;
  const updateCodePreview=async()=>{
    const codes=[...new Set(String(codeInput.value||'').split(/[,;\s]+/).map(normalizeItemCode).filter(Boolean))];
    if(!codes.length||mode.value==='edit'){
      codePreviewRequest++;
      codePreview.classList.add('hidden');
      codePreview.innerHTML='';
      return;
    }
    const requestId=++codePreviewRequest;
    codePreview.classList.remove('hidden');
    codePreview.innerHTML='<span class="muted">Conferindo pares e placas compartilhadas…</span>';
    try{
      const preview=await post('/api/folders/resolve-codes',{codes});
      if(requestId!==codePreviewRequest)return;
      const resolvedItems=(preview.items||[]).map(item=>`<li><strong class="mono">${esc(item.display_code||formatItemCode(item.code))}</strong><span class="subtext">${item.requested?'Código informado':'Incluído por relação confirmada'}${item.gar?` · GAR ${esc(item.gar)}`:''}${item.cut_code?` · COBOL ${esc(formatItemCode(item.cut_code))}`:''}${item.source_conflict?' · <b>Revisão DBFTP necessária</b>':''}</span></li>`).join('');
      const sharedGroups=(preview.shared_plate_groups||[]).map(group=>`<li><strong>${group.codes.map(code=>esc(formatItemCode(code))).join(' + ')}</strong><span class="subtext">Conjunto completo de placas: ${(group.plates||[]).map(plate=>`${esc(plate.plate_code)} · ${esc(plate.color||'cor pendente')}`).join(' / ')}</span></li>`).join('');
      codePreview.innerHTML=`<strong>${(preview.items||[]).length} código(s) serão associados</strong><ul>${resolvedItems}</ul>${sharedGroups?`<div class="divider"></div><strong>Códigos com o mesmo conjunto técnico de placas</strong><ul>${sharedGroups}</ul>`:''}<small>O vínculo técnico não confirma que a placa está fisicamente guardada nesta pasta. Sobreposição parcial de placas não inclui outros jogos.</small>`;
    }catch(error){
      if(requestId!==codePreviewRequest)return;
      codePreview.innerHTML=`<span class="warning-text">Não foi possível resolver os códigos: ${esc(error.message)}</span>`;
    }
  };
  const syncMode=()=>{
    const value=mode.value;
    codesField.classList.toggle('hidden',value==='edit');
    createFields.classList.toggle('hidden',value!=='create');
    targetFields.classList.toggle('hidden',value==='create');
    editFields.classList.toggle('hidden',value!=='edit');
    $('#location-codes').required=value!=='edit';
    createFields.querySelectorAll('input').forEach(x=>x.required=value==='create' && ['sequence_number','cabinet','drawer'].includes(x.name));
    editFields.querySelectorAll('input').forEach(x=>x.required=value==='edit' && ['edit_cabinet','edit_drawer'].includes(x.name));
    $('#target-folder-id').required=value!=='create';
    submit.textContent=value==='create'?'Cadastrar':value==='add'?'Vincular códigos':'Salvar alterações';
    note.textContent=value==='edit'?'O endereço será atualizado para todos os códigos da pasta e ficará registrado no histórico.':value==='add'?'Pares confirmados e conjuntos completos de placas serão associados. Compartilhamentos parciais não misturam jogos.':seq.configured?'A sequência sugerida pode ser editada. Números usados ou reservados não podem ser reutilizados.':'Informe a sequência manualmente; o próximo número será baseado nela.';
    if(value==='edit'){
      codePreviewRequest++;
      codePreview.classList.add('hidden');
    }
  };
  mode.addEventListener('change',syncMode);
  codeInput.addEventListener('input',()=>{
    codePreviewRequest++;
    clearTimeout(window._locationCodePreviewTimer);
    window._locationCodePreviewTimer=setTimeout(updateCodePreview,320);
  });
  syncMode();
  if(seedCode) updateCodePreview();
  $('#go-consult').addEventListener('click',()=>navigate('consult'));
  $('#target-folder-search').addEventListener('input',e=>{
    const q=e.target.value.trim();
    clearTimeout(window._folderLookupTimer);
    window._folderLookupTimer=setTimeout(async()=>{
      try{
        const d=await api(`/api/folders?q=${encodeURIComponent(q)}&limit=100&offset=0`);
        const select=$('#target-folder-id');
        select.innerHTML='<option value="">Selecione uma pasta</option>'+d.folders.map(f=>`<option value="${f.id}">${esc(f.sequence_number)} · Armário ${esc(f.cabinet)} · Gaveta ${esc(f.drawer)} · ${f.codes.length} código(s)</option>`).join('');
      }catch(err){toast(err.message,'error')}
    },220);
  });
  $('#target-folder-id').addEventListener('change',async()=>{
    if(mode.value!=='edit'||!$('#target-folder-id').value)return;
    try{const f=await api(`/api/folders/${$('#target-folder-id').value}`);$('#location-register-form [name=edit_cabinet]').value=f.cabinet||'';$('#location-register-form [name=edit_drawer]').value=f.drawer||'';$('#location-register-form [name=edit_notes]').value=f.notes||'';}catch(err){toast(err.message,'error')}
  });
  if(seedCode){
    try{
      const lookup=await api(`/api/catalog/lookup?q=${encodeURIComponent(seedCode)}&limit=10`);
      const selected=lookup.items.find(x=>x.code===seedCode);
      if(selected?.folder_id){
        const select=$('#target-folder-id');
        if(![...select.options].some(o=>Number(o.value)===selected.folder_id)){
          const f=await api(`/api/folders/${selected.folder_id}`);
          select.add(new Option(`${f.sequence_number} · Armário ${f.cabinet} · Gaveta ${f.drawer} · ${f.codes.length} código(s)`,String(f.id)));
        }
        mode.value='edit';syncMode();select.value=String(selected.folder_id);select.dispatchEvent(new Event('change'));
      }
    }catch{}
  }
  $('#location-register-form').addEventListener('submit',async e=>{
    e.preventDefault();
    const form=e.currentTarget;if(!form.reportValidity())return;
    const fd=new FormData(form);const modeValue=fd.get('mode');
    const codes=String(fd.get('codes')||'').split(/[,;\s]+/).map(x=>normalizeItemCode(x)).filter(Boolean);
    submit.disabled=true;
    try{
      let folderId;
      if(modeValue==='create'){
        const sequenceNumber=Number(fd.get('sequence_number'));
        const payload={cabinet:fd.get('cabinet'),drawer:fd.get('drawer'),item_codes:codes,notes:fd.get('notes')||null};
        if(sequenceNumber!==suggestedSequence)payload.sequence_number=sequenceNumber;
        const result=await post('/api/folders',payload);
        folderId=result.id;toast('Pasta ' + result.sequence_number + ' cadastrada com ' + result.codes.length + ' código(s).');
      }else if(modeValue==='add'){
        folderId=Number(fd.get('folder_id'));
        const result=await post(`/api/folders/${folderId}/items/batch`,{codes});
        toast(result.inserted_count + ' novo(s) código(s) vinculado(s) à pasta ' + result.folder.sequence_number + '.');
      }else{
        folderId=Number(fd.get('folder_id'));
        await patch(`/api/folders/${folderId}`,{cabinet:fd.get('edit_cabinet'),drawer:fd.get('edit_drawer'),notes:fd.get('edit_notes')||null});
        toast('Endereço da pasta atualizado e registrado no histórico.');
      }
      await renderFolderDetail(folderId);
    }catch(err){toast(err.message,'error')}
    finally{submit.disabled=false}
  });
}

async function renderConsult(q=''){
  setActive('consult');
  setContent(`${pageHeading('CONSULTA','Consulta','Busque pelo código do item, COBOL, impressão, GAR ou pasta.')}<div class="consult-search-row"><div class="searchbar searchbar-primary searchbar-large" style="flex:1"><span>⌕</span><input id="consult-query" placeholder="Código do item, COBOL, impressão, GAR ou pasta…" value="${esc(q)}"></div><button class="btn btn-primary" id="consult-search">Consultar</button></div><div id="consult-results"><div class="empty-state">Digite um código ou parte da descrição para consultar.</div></div>`);
  const run=async value=>{
    const term=value.trim();if(term.length<2){$('#consult-results').innerHTML='<div class="empty-state">Digite pelo menos dois caracteres.</div>';return}
    $('#consult-results').innerHTML='<div class="page-loading">Consultando cadastro e localizações…</div>';
    try{
      const d=await api(`/api/catalog/lookup?q=${encodeURIComponent(term)}&limit=100`);
      const rows=d.items.map(i=>{
        const external=!!i.external_location;
        const location=external?badge(i.external_location,'amber'):i.machine_location?esc(i.display_location):i.folder_address?esc(i.folder_address):badge('Sem localização','red');
        const cabinet=external?'—':esc(i.cabinet||'—');
        const drawer=external?'Externo':esc(i.drawer||'—');
        const status=i.source_conflict?badge('Conflito DBFTP','red'):i.folder_address?(i.folder_physical_verified?badge('Endereço cadastrado','green'):badge('Importado · revisar','amber')):badge('Não cadastrado','red');
        const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(i.item_code||i.code))}</span>`;
        const identifiers = `COBOL: ${i.cut_code?esc(formatItemCode(i.cut_code)):'—'} · Impressão: ${i.print_code?esc(formatItemCode(i.print_code)):'—'} · GAR: ${i.gar?esc(i.gar):'—'}`;
        const movementAction=['admin','operator'].includes(currentUser.role)?`<button class="btn btn-secondary btn-small" data-open-movement="${esc(i.code)}">Movimentar</button>`:'';
        const movementStatus=i.current_state?badge(itemMovementStateLabel(i.current_state),'blue'):badge('Sem registro');
        const actions=`<div class="table-actions"><button class="btn btn-primary btn-small" data-open-item="${esc(i.code)}">Ver item</button>${movementAction}<button class="btn btn-secondary btn-small" data-print-code="${esc(i.code)}">Localizador</button>${currentUser.role==='admin'&&i.side==='frente'?`<button class="btn btn-secondary btn-small" data-external-code="${esc(i.code)}" data-external-current="${esc(i.external_location||'')}">Local externo</button>`:''}${currentUser.role==='admin'?`<button class="btn btn-secondary btn-small" data-register-code="${esc(i.code)}">Cadastro</button>`:''}</div>`;
        return `<tr><td>${codeDisplay}<span class="subtext">${esc(i.side||'')}</span></td><td>${esc(i.description||'—')}<span class="subtext">${identifiers}</span><span class="subtext">Anterior: ${esc(i.previous_code||'—')} · Projeto: ${esc(i.project_code||'—')}</span></td><td>${location}</td><td>${cabinet}</td><td>${drawer}</td><td>${movementStatus}</td><td>${status}</td><td>${actions}</td></tr>`;
      }).join('');
      $('#consult-results').innerHTML=`<div class="results-meta"><span><strong>${d.total.toLocaleString('pt-BR')}</strong> item(ns) encontrado(s)</span><button class="btn btn-secondary btn-small" id="consult-print-all" ${d.items.length?'':'disabled'}>Imprimir localizadores desta busca</button></div>${table(['CÓDIGO DO ITEM','DESCRIÇÃO / REFERÊNCIAS','LOCALIZAÇÃO','ARMÁRIO','GAVETA','SITUAÇÃO','CADASTRO','AÇÕES'],rows,'Nenhum código encontrado no cadastro DBFTP.')}`;
      $('#consult-print-all')?.addEventListener('click',()=>printLocalizers(d.items.slice(0,100).map(x=>x.code)));
      $$('[data-open-item]').forEach(b=>b.addEventListener('click',()=>renderItemDetails(b.dataset.openItem)));
      $$('[data-open-movement]').forEach(b=>b.addEventListener('click',()=>renderItemDetails(b.dataset.openMovement,'movement')));
      $$('[data-print-code]').forEach(b=>b.addEventListener('click',()=>printLocalizers([b.dataset.printCode])));
      $$('[data-external-code]').forEach(b=>b.addEventListener('click',()=>externalLocationModal(b.dataset.externalCode, b.dataset.externalCurrent, () => run($('#consult-query').value))));
      $$('[data-register-code]').forEach(b=>b.addEventListener('click',()=>{registerSeedCode=b.dataset.registerCode;navigate('register')}));
    }catch(err){$('#consult-results').innerHTML=`<div class="page-note">${esc(err.message)}</div>`}
  };
  $('#consult-search').addEventListener('click',()=>run($('#consult-query').value));
  $('#consult-query').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();run(e.currentTarget.value)}});
  if(q)run(q);
}

async function renderRelationships(q=''){
  setActive('relationships');
  setContent(`${pageHeading('RELACIONAMENTO ENTRE ITENS','Aproveitamentos','Veja quais itens compartilham placas. Cada placa continua sendo um único registro no estoque.')}<div class="consult-search-row"><div class="searchbar searchbar-primary searchbar-large" style="flex:1"><span>⌕</span><input id="relationship-query" placeholder="Código do item, COBOL, impressão, GAR ou descrição…" value="${esc(q)}"></div><button class="btn btn-primary" id="relationship-search">Ver relações</button></div><div class="relationship-intro"><div class="relationship-intro-icon">⌘</div><div><strong>Como interpretar</strong><p>Veja o par frente/verso, as placas exclusivas e os itens que compartilham cada placa.</p></div></div><div id="relationship-results"><div class="empty-state">Pesquise um código para visualizar seus aproveitamentos.</div></div>`);
  const run=async value=>{
    const term=value.trim();if(term.length<2){$('#relationship-results').innerHTML='<div class="empty-state">Digite pelo menos dois caracteres.</div>';return}
    $('#relationship-results').innerHTML='<div class="page-loading">Localizando códigos…</div>';
    try{
      const d=await api(`/api/catalog/lookup?q=${encodeURIComponent(term)}&limit=80`);
      const rows=d.items.map(i=>{
        const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(i.item_code||i.code))}</span>`;
        return `<tr><td>${codeDisplay}<span class="subtext">${esc(i.side||'Código do item')}</span></td><td>${esc(i.description||'—')}</td><td>${esc(i.display_location||i.external_location||i.folder_address||'Sem localização')}</td><td>${i.source_conflict?badge('Revisar DBFTP','red'):i.folder_address?badge('Endereço cadastrado','green'):badge('Sem localização','amber')}</td><td><button class="btn btn-primary btn-small" data-relationship-open="${esc(i.code)}">Ver aproveitamentos</button></td></tr>`;
      }).join('');
      $('#relationship-results').innerHTML=`<div class="results-meta"><span><strong>${d.total.toLocaleString('pt-BR')}</strong> resultado(s)</span></div>${table(['CÓDIGO','ITEM','LOCALIZAÇÃO','SITUAÇÃO','AÇÃO'],rows,'Nenhum item encontrado.')}`;
      $$('[data-relationship-open]').forEach(b=>b.addEventListener('click',()=>renderItemDetails(b.dataset.relationshipOpen)));
    }catch(err){$('#relationship-results').innerHTML=`<div class="page-note">${esc(err.message)}</div>`}
  };
  $('#relationship-search').addEventListener('click',()=>run($('#relationship-query').value));
  $('#relationship-query').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();run(e.currentTarget.value)}});
  if(q)run(q);
}

async function renderItemDetails(code, tab='movement'){
  const normalized=normalizeItemCode(code);
  setActive('item-detail');
  setContent('<div class="page-loading">Carregando ficha operacional do item…</div>');
  try{
    const d=await api(`/api/items/${encodeURIComponent(normalized)}/relationships`);
    const item=d.item, pair=d.pair, summary=d.summary;
    const pairCard=(entry,side)=>entry?`<div class="pair-code-card ${side==='frente'?'front-card':'reverse-card'}"><span class="pair-side">${side==='frente'?'FRENTE':'VERSO'}</span><strong>${esc(entry.display_code)}</strong><small>${esc(entry.description||'Descrição não informada')}</small><span class="pair-location">${esc(entry.location||'Local não cadastrado')}</span></div>`:`<div class="pair-code-card pair-missing"><span class="pair-side">${side==='frente'?'FRENTE':'VERSO'}</span><strong>Par não encontrado</strong><small>Não há código complementar confirmado no catálogo.</small></div>`;
    const pairMarkup=pair.front||pair.reverse?`<section class="detail-panel pair-panel"><div class="detail-panel-head"><div><h2>Frente e verso</h2><p>Par técnico frente/verso do mesmo jogo. Na rotina normal, ambos ficam na mesma pasta; Ethos é uma exceção de custódia.</p></div>${badge(pair.label||'Par relacionado',pair.external_exception?'amber':'green')}</div><div class="pair-grid">${pairCard(pair.front,'frente')}<div class="pair-link-mark">↔</div>${pairCard(pair.reverse,'verso')}</div>${pair.external_exception?`<div class="special-location-note"><strong>Exceção ${esc(pair.front?.external_location||'externa')}</strong><span>Frente na empresa externa; verso permanece na PP Print${pair.reverse?.machine_location?` · ${esc(pair.reverse.machine_location)}`:''}, no endereço interno do jogo.</span></div>`:`<div class="pair-standard-note">check ${pair.same_folder?'Frente e verso vinculados à mesma pasta.':'Par relacionado; confira o endereço de cada código.'}</div>`}</section>`:'';
    const plateCount=Number(summary.total_plates||0);
    const plateCards=d.plates.map(p=>`<article class="use-plate-card"><div class="use-plate-top"><div><span class="plate-overline">PLACA FÍSICA</span><h3>${esc(p.plate_code)}</h3><span class="muted">${esc(p.color)}${p.pantone?` · ${esc(p.pantone)}`:''}</span></div>${p.is_shared?badge(`Compartilhada · ${p.shared_with.length} outro(s)`,'blue'):badge('Exclusiva deste item','green')}</div><div class="use-plate-meta"><span>${custodyBadge(p.custody)}</span><span>${availabilityBadge(p.availability)}</span></div><div class="use-plate-location"><span>Localização física</span><strong>${esc(p.location)}</strong></div><div class="use-plate-links"><span>Itens que utilizam esta placa</span><div>${p.linked_items.map(x=>`<button class="code-link" data-related-open="${esc(x.code)}">${esc(x.display_code)} ${x.side==='frente'?'· Frente':x.side==='verso'?'· Verso':''}</button>`).join('')}</div></div>${p.review_required?`<div class="plate-review-note">warn Placa com revisão técnica pendente.</div>`:''}</article>`).join('');
    const relatedRows=d.related_items.map(r=>`<tr><td>${itemCodeMarkup(r.code)}<span class="subtext">${esc(r.side||'Item relacionado')}</span></td><td>${esc(r.description||'—')}</td><td>${esc(r.location||'Sem localização')}</td><td><strong>${r.shared_plate_count}</strong></td><td><button class="btn btn-secondary btn-small" data-related-open="${esc(r.code)}">Abrir item</button></td></tr>`).join('');
    const tabMarkup=`<div class="detail-tabs"><button class="detail-tab ${tab==='movement'?'active':''}" data-detail-tab="movement">⇄ Situação e histórico do item</button><button class="detail-tab ${tab==='relationships'?'active':''}" data-detail-tab="relationships">⌘ Relacionamentos</button><button class="detail-tab ${tab==='utilization'?'active':''}" data-detail-tab="utilization">▧ Placas vinculadas</button><button class="detail-tab ${tab==='history'?'active':''}" data-detail-tab="history">◷ Histórico das placas</button><button class="detail-tab ${tab==='notes'?'active':''}" data-detail-tab="notes">▤ Qualidade do cadastro</button></div><div id="item-detail-tab-content"></div>`;
    const locationMarkup=`<section class="detail-panel location-panel"><div class="detail-panel-head"><div><h2>Localização atual</h2><p>Endereço associado a este código.</p></div><span class="location-pin">⌖</span></div><strong class="location-value">${esc(item.location||'Sem localização')}</strong><div class="location-caption">${item.external_location?'Localização externa':item.machine_location?'Equipamento / máquina · localização manual':item.folder_address?'Pasta · armário · gaveta':'Ainda não cadastrado'}</div>${item.source_conflict?`<div class="plate-review-note">warn Este código possui conflito de origem no DBFTP.</div>`:''}</section>`;
    const itemDetailTitle = `
      <div class="item-detail-title">
        <div>
          <span class="eyebrow">CADASTRO TÉCNICO · DBFTP</span>
          <h1>${esc(item.display_code)}</h1>
          <p>${esc(item.description||'Descrição não informada')} <span>·</span> ${esc(item.side||'Código do item')}</p>
          <div class="item-code-badges" style="margin-top:8px;display:flex;flex-wrap:wrap;gap:8px;align-items:center">
            ${item.item_code ? `
              <span class="badge badge-blue" style="font-size:var(--fs-sm);padding:4px 10px">
                Código do item: <strong>${esc(formatItemCode(item.item_code))}</strong>
              </span>
            ` : ''}
            ${item.cut_code ? `
              <span class="badge badge-gray" style="font-size:var(--fs-sm);padding:4px 10px">
                COBOL: <strong>${esc(formatItemCode(item.cut_code))}</strong>
              </span>
            ` : ''}
            ${item.print_code ? `
              <span class="badge badge-gray" style="font-size:var(--fs-sm);padding:4px 10px">
                Código de impressão: <strong>${esc(item.print_code)}</strong>
              </span>
            ` : ''}
            ${item.previous_code ? `
              <span class="badge badge-gray" style="font-size:var(--fs-sm);padding:4px 10px">
                Código anterior: <strong>${esc(item.previous_code)}</strong>
              </span>
            ` : ''}
            ${item.project_code ? `
              <span class="badge badge-gray" style="font-size:var(--fs-sm);padding:4px 10px">
                Projeto: <strong>${esc(item.project_code)}</strong>
              </span>
            ` : ''}
            ${item.gar ? `
              <span class="badge badge-gray" style="font-size:var(--fs-sm);padding:4px 10px">
                GAR: <strong>${esc(item.gar)}</strong>
              </span>
            ` : ''}
          </div>
        </div>
        <div class="detail-actions">
          <button class="btn btn-secondary" id="detail-print">▤ Localizador</button>
          <button class="btn btn-secondary" id="detail-folder" ${item.folder_id?'':'disabled'}>⌖ Abrir pasta</button>
          ${currentUser.role==='admin'?`${item.side==='frente'?`<button class="btn btn-secondary" id="detail-external">Local externo</button>`:''}<button class="btn btn-secondary" id="detail-edit-item">Editar dados do item</button><button class="btn btn-primary" id="detail-edit">Editar localização</button>`:''}
        </div>
      </div>
    `;
    setContent(`<div class="item-detail-page"><div class="detail-breadcrumb"><button class="text-link" data-back-consult>← Voltar</button><span>/</span><strong>DETALHES DO ITEM</strong></div>${itemDetailTitle}
      <div class="item-detail-summary"><div class="detail-main-column"><section class="detail-panel item-status-panel"><div><span class="eyebrow">SITUAÇÃO OPERACIONAL DO ITEM</span><strong>${esc(itemMovementStateLabel(item.current_state))}</strong><p>O estado do item não altera a custódia física das placas.</p></div><button class="btn btn-primary" data-detail-tab="movement">Registrar movimentação</button></section>${pairMarkup}</div><div class="detail-side-column">${locationMarkup}<section class="detail-panel mini-summary"><span class="eyebrow">ITENS RELACIONADOS</span><strong>${summary.related_item_count}</strong><p>outro(s) item(ns) compartilham placas com este código.</p><button class="text-link" data-detail-tab="relationships">Ver relacionamentos →</button></section></div></div>
      ${tabMarkup}
    </div>`);
    $('#detail-print')?.addEventListener('click',()=>printLocalizers([item.code]));
    $('#detail-folder')?.addEventListener('click',()=>item.folder_id?renderFolderDetail(Number(item.folder_id)):toast('Este código não possui pasta interna vinculada.','error'));
    $('#detail-external')?.addEventListener('click',()=>externalLocationModal(item.code, item.external_location, () => renderItemDetails(item.code, tab)));
    $('#detail-edit-item')?.addEventListener('click',()=>editItemModal(item,()=>renderItemDetails(item.code,tab)));
    $('#detail-edit')?.addEventListener('click',()=>{registerSeedCode=item.code;navigate('register')});
    $('[data-back-consult]')?.addEventListener('click',()=>navigate('consult'));
    const renderTab=async selected=>{
      $$('.detail-tab').forEach(b=>b.classList.toggle('active',b.dataset.detailTab===selected));
      const root=$('#item-detail-tab-content');
      if(selected==='relationships'){
        root.innerHTML=`<div class="relationship-grid"><section class="detail-panel"><div class="detail-panel-head"><div><h2>Itens que compartilham placas</h2><p>Relação inversa: outros códigos vinculados à mesma placa física.</p></div>${badge(`${d.related_items.length} item(ns)`,'blue')}</div>${table(['CÓDIGO DO ITEM','DESCRIÇÃO','LOCALIZAÇÃO','PLACAS EM COMUM','AÇÃO'],relatedRows,'Nenhum outro item compartilha placas físicas com este código.')}</section><aside class="detail-panel relationship-aside"><h3>Como ler esta relação</h3><p>Uma mesma identificação de placa aparece uma única vez no estoque, mesmo quando atende a vários itens.</p><div class="legend-line"><span class="legend-dot shared"></span> Compartilhada com outros itens</div><div class="legend-line"><span class="legend-dot exclusive"></span> Exclusiva deste item</div></aside></div>`;
      }else if(selected==='utilization'){
        root.innerHTML=`<section class="detail-panel plate-summary-panel"><div class="detail-panel-head"><div><h2>Placas vinculadas a este item</h2><p>${plateCount} placa(s) física(s); informação complementar ao código, pasta e situação do item.</p></div>${badge(`${summary.shared_plates} compartilhada(s)`,'blue')}</div><div class="plate-summary-stats"><div><strong>${summary.total_plates}</strong><span>Total</span></div><div><strong>${summary.shared_plates}</strong><span>Compartilhadas</span></div><div><strong>${summary.exclusive_plates}</strong><span>Exclusivas</span></div></div></section><div class="use-plate-grid">${plateCards||'<div class="detail-panel empty-state">Nenhuma placa física vinculada ao código. O catálogo técnico não substitui a conferência física.</div>'}</div>`;
      }else if(selected==='movement'){
        const history=await api(`/api/items/${encodeURIComponent(normalized)}/movements`);
        const stateOptions=[['received','Recebido'],['stored','Guardado'],['glued','Colado'],['in_machine','Em máquina'],['unglued','Descolado'],['other','Outro']];
        const historyRows=history.events.map(e=>`<div class="timeline-item"><span class="timeline-dot"></span><div><strong>${esc(itemMovementStateLabel(e.previous_state))} → ${esc(itemMovementStateLabel(e.new_state))}</strong><span>${fmtDate(e.created_at)} · ${esc(e.actor||'Operador')}${e.folder_address?` · ${esc(e.folder_address)}`:''}</span><p>${esc([e.op_number?`OP ${e.op_number}`:null,e.notes].filter(Boolean).join(' · ')||'—')}</p></div></div>`).join('');
        root.innerHTML=`<div class="relationship-grid item-movement-grid"><section class="detail-panel"><div class="detail-panel-head"><div><h2>Situação atual</h2><p>Estados operacionais vinculados ao item, separados da custódia das placas.</p></div>${badge(itemMovementStateLabel(history.current_state),history.current_state?'blue':'')}</div><form id="item-movement-form" class="form-grid"><div class="form-field"><label>Novo estado<select name="new_state" required>${stateOptions.map(([value,label])=>`<option value="${value}">${label}</option>`).join('')}</select></label></div><div class="form-field"><label>OP (opcional)<input name="op_number" maxlength="40" placeholder="Número da OP"></label></div><div class="form-field full"><label>Observação (opcional)<textarea name="notes" maxlength="1000" rows="2" placeholder="Detalhe operacional"></textarea></label></div><div class="form-field full"><button class="btn btn-primary" type="submit">Registrar movimentação do item</button></div></form></section><section class="detail-panel"><div class="detail-panel-head"><div><h2>Histórico do item</h2><p>Registro cronológico com usuário, pasta/localização e OP.</p></div>${badge(`${history.events.length} evento(s)`,'blue')}</div>${historyRows?`<div class="timeline-list">${historyRows}</div>`:'<div class="empty-state">Nenhuma movimentação operacional registrada para este item.</div>'}</section></div>`;
        $('#item-movement-form')?.addEventListener('submit',async e=>{e.preventDefault();const form=new FormData(e.currentTarget);const submit=e.currentTarget.querySelector('[type="submit"]');submit.disabled=true;try{await api(`/api/items/${encodeURIComponent(normalized)}/movements`,{method:'POST',body:JSON.stringify({new_state:form.get('new_state'),op_number:form.get('op_number'),notes:form.get('notes')})});toast('Movimentação do item registrada.');await renderItemDetails(item.code,'movement')}catch(err){toast(err.message,'error');submit.disabled=false}});
      }else if(selected==='history'){
        root.innerHTML='<div class="detail-panel"><div class="page-loading">Carregando histórico das placas…</div></div>';
        const histories=await Promise.all(d.plates.map(async p=>{try{return {plate:p,history:await api(`/api/plates/${p.id}/history`)}}catch{return {plate:p,history:{movements:[],versions:[],defects:[]}}}}));
        const events=[];
        for(const h of histories){for(const m of h.history.movements||[])events.push({date:m.created_at,plate:h.plate.plate_code,text:`${stateLabel(m.from)} -> ${stateLabel(m.to)}`,note:[m.op_number?`OP ${m.op_number}`:null,m.note||m.event_type].filter(Boolean).join(' · ')});for(const v of h.history.versions||[])events.push({date:v.created_at,plate:h.plate.plate_code,text:`Regravação ${v.old_code} -> ${v.new_code}`,note:v.notes||'Versão substituída'});for(const x of h.history.defects||[])events.push({date:x.created_at,plate:h.plate.plate_code,text:'Registro de dano',note:x.description})}
        events.sort((a,b)=>new Date(b.date)-new Date(a.date));
        root.innerHTML=`<section class="detail-panel"><div class="detail-panel-head"><div><h2>Histórico das placas vinculadas</h2><p>Eventos reais de movimentação, dano e regravação.</p></div></div>${events.length?`<div class="timeline-list">${events.map(e=>`<div class="timeline-item"><span class="timeline-dot"></span><div><strong>${esc(e.text)}</strong><span>${esc(e.plate)} · ${fmtDate(e.date)}</span><p>${esc(e.note||'—')}</p></div></div>`).join('')}</div>`:'<div class="empty-state">Não há eventos de histórico para as placas deste item.</div>'}</section>`;
      }else{
        root.innerHTML=`<section class="detail-panel"><div class="detail-panel-head"><div><h2>Observações e qualidade do cadastro</h2><p>Informações de origem que merecem atenção antes de qualquer alteração.</p></div></div><div class="detail-note-row"><span>Conflito de origem</span>${item.source_conflict?badge('Requer revisão','red'):badge('Sem conflito informado','green')}</div><div class="detail-note-row"><span>Identificação do processo</span><strong>${esc(item.side||'Indefinido')}</strong></div><div class="detail-note-row"><span>Localização</span><strong>${esc(item.location||'—')}</strong></div><div class="detail-note-row"><span>Localização de origem / DBFTP</span><strong>${esc(item.source_review_note||'Sem observação de origem')}</strong></div><div class="page-note">O vínculo técnico entre itens e placas não confirma, sozinho, que a placa foi localizada fisicamente. A confirmação física permanece registrada separadamente.</div></section>`;
      }
      $$('[data-related-open]').forEach(b=>b.addEventListener('click',()=>renderItemDetails(b.dataset.relatedOpen)));
    };
    await renderTab(tab);
    $$('[data-detail-tab]').forEach(b=>b.addEventListener('click',()=>renderTab(b.dataset.detailTab)));
  }catch(err){setContent(`${pageHeading('APROVEITAMENTOS','Não foi possível abrir este item',esc(err.message))}<button class="btn btn-secondary" data-go="relationships">Voltar à busca</button>`)}
}


async function renderLocator(q=''){
  setActive('locator');locatorSelected=new Set();locatorItems=[];
  setContent(`${pageHeading('IDENTIFICAÇÃO PARA IMPRESSÃO','Localizador','Imprima o identificador de um item ou de até 100 itens no padrão do DBFTP.')}<div class="panel"><div class="panel-body"><div class="toolbar"><div class="toolbar-left" style="flex:1"><div class="searchbar searchbar-primary" style="flex:1"><span>⌕</span><input id="locator-query" placeholder="Código do item, COBOL, impressão, GAR ou descrição…" value="${esc(q)}"></div><button class="btn btn-primary" id="locator-search">Buscar itens</button></div><div class="toolbar-right"><span class="muted" id="locator-selected-count">0 selecionados</span><button class="btn btn-secondary" id="locator-print" disabled>Imprimir selecionados (A4) ↗</button></div></div><div class="page-note">Cada página mostra o código, a descrição, posições técnicas e a localização física ou externa. A impressão fica registrada na auditoria.</div></div></div><div id="locator-results" style="margin-top:14px"><div class="empty-state">Pesquise itens para preparar a impressão.</div></div>`);
  const updateCount=()=>{const count=locatorSelected.size;$('#locator-selected-count').textContent=`${count} selecionado(s)`;$('#locator-print').disabled=count===0||count>100;$('#locator-print').textContent=count>100?'Limite de 100 por lote':'Imprimir selecionados (A4) ↗'};
      const run=async value=>{
    const term=value.trim();if(term.length<2){$('#locator-results').innerHTML='<div class="empty-state">Digite pelo menos dois caracteres.</div>';return}
    $('#locator-results').innerHTML='<div class="page-loading">Buscando códigos e montando prévia…</div>';
    try{
      const d=await api(`/api/catalog/lookup?q=${encodeURIComponent(term)}&limit=100`);locatorItems=d.items;
      const rows=d.items.map(i=>{
        const codeDisplay = `<span class="item-code item-code-blue">${esc(formatItemCode(i.item_code||i.code))}</span>`;
        const refs=`COBOL: ${i.cut_code?esc(formatItemCode(i.cut_code)):'—'} · Impressão: ${i.print_code?esc(formatItemCode(i.print_code)):'—'} · GAR: ${i.gar?esc(i.gar):'—'}`;
        return `<tr><td><input type="checkbox" data-select-locator="${esc(i.code)}" ${locatorSelected.has(i.code)?'checked':''}></td><td>${codeDisplay}</td><td>${esc(i.description||'—')}<span class="subtext">${refs}</span></td><td>${esc(i.external_location||i.folder_address||'A confirmar')}</td><td>${i.source_conflict?badge('Revisar DBFTP','red'):i.folder_address?badge('Endereço vinculado','green'):badge('A confirmar','amber')}</td></tr>`;
      }).join('');
      $('#locator-results').innerHTML=`<div class="toolbar"><span class="muted">${d.total.toLocaleString('pt-BR')} resultado(s); até 100 exibidos.</span><div class="table-actions"><button class="btn btn-secondary btn-small" id="locator-select-visible">Selecionar resultados</button><button class="btn btn-secondary btn-small" id="locator-clear">Limpar seleção</button></div></div>${table(['','CÓDIGO DO ITEM','ITEM / REFERÊNCIAS','LOCALIZAÇÃO','SITUAÇÃO'],rows,'Nenhum código encontrado.')}`;
      $$('[data-select-locator]').forEach(input=>input.addEventListener('change',()=>{if(input.checked)locatorSelected.add(input.dataset.selectLocator);else locatorSelected.delete(input.dataset.selectLocator);updateCount()}));
      $('#locator-select-visible')?.addEventListener('click',()=>{d.items.forEach(i=>locatorSelected.add(i.code));renderLocatorSelection();updateCount()});
      $('#locator-clear')?.addEventListener('click',()=>{locatorSelected.clear();renderLocatorSelection();updateCount()});
      updateCount();
    }catch(err){$('#locator-results').innerHTML=`<div class="page-note">${esc(err.message)}</div>`}
  };
  const renderLocatorSelection=()=>{$$('[data-select-locator]').forEach(input=>input.checked=locatorSelected.has(input.dataset.selectLocator));};
  $('#locator-search').addEventListener('click',()=>run($('#locator-query').value));
  $('#locator-query').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();run(e.currentTarget.value)}});
  $('#locator-print').addEventListener('click',()=>printLocalizers([...locatorSelected]));
  if(q)run(q);
  updateCount();
}

async function printLocalizers(codes){
  const selected=[...new Set((codes||[]).map(x=>normalizeItemCode(x)).filter(Boolean))];
  if(!selected.length)return toast('Selecione ao menos um código.','error');
  if(selected.length>100)return toast('A impressão aceita até 100 localizadores por lote.','error');
  const printWindow=window.open('about:blank','_blank');
  try{
    const response=await api('/api/localizador/pdf',{method:'POST',body:JSON.stringify({codes:selected})});
    const blob=await response.blob();const url=URL.createObjectURL(blob);
    if(printWindow){printWindow.location=url;printWindow.focus();}
    else{
      const box=document.createElement('div');box.className='toast success';
      const link=document.createElement('a');link.href=url;link.target='_blank';link.rel='noopener';link.textContent='Abrir PDF do localizador';link.style.color='#fff';link.style.fontWeight='700';
      const closeBtn=document.createElement('button');closeBtn.textContent='✕';closeBtn.className='icon-btn';closeBtn.style.color='#fff';closeBtn.style.marginLeft='10px';closeBtn.addEventListener('click',()=>box.remove());
      box.append(link,closeBtn);$('#toast-region').append(box);
      setTimeout(()=>box.remove(),30000);
    }
    setTimeout(()=>URL.revokeObjectURL(url),120000);
    toast(selected.length + ' localizador(es) preparado(s) para impressão.');
  }catch(err){if(printWindow)printWindow.close();toast(err.message,'error')}
}

async function renderUsers(){
  setActive('users');
  const d=await api('/api/admin/users');
  const rows=d.users.map(u=>`<tr><td><strong>${esc(u.full_name)}</strong>${u.id===currentUser.id?' <span class="badge badge-blue">Você</span>':''}<span class="subtext">@${esc(u.username)}</span></td><td>${u.role==='admin'?badge('ADM','blue'):badge('Operador')}</td><td>${u.active?badge('Ativo','green'):badge('Inativo','red')}</td><td>${fmtDate(u.last_login_at)}</td><td><div class="table-actions"><button class="btn btn-secondary btn-small" data-toggle-user="${u.id}" data-active="${u.active}" ${u.id===currentUser.id?'disabled':''}>${u.active?'Desativar':'Ativar'}</button><button class="btn btn-secondary btn-small" data-reset-pw="${u.id}">Redefinir senha</button></div></td></tr>`).join('');
  const actions=`<button class="btn btn-primary" id="new-user">＋ Novo usuário</button>`;
  setContent(`${pageHeading('ADMINISTRAÇÃO','Usuários','Contas com perfil ADM ou Operador.',actions)}${table(['USUÁRIO','PERFIL','STATUS','ÚLTIMO ACESSO','AÇÕES'],rows)}`);
  $('#new-user').addEventListener('click',newUserModal);
  $$('[data-toggle-user]').forEach(b=>b.addEventListener('click',async()=>{try{await patch(`/api/admin/users/${b.dataset.toggleUser}`,{active:b.dataset.active!=='true'});toast('Acesso atualizado.');renderUsers()}catch(e){toast(e.message,'error')}}));
  $$('[data-reset-pw]').forEach(b=>b.addEventListener('click',()=>{const u=d.users.find(x=>x.id===Number(b.dataset.resetPw));if(u)resetPasswordModal(u);}));
}
function resetPasswordModal(u){
  openModal(`Redefinir senha · @${esc(u.username)}`,`<form id="reset-pw-form" class="form-stack"><div class="page-note">Ao redefinir a senha, todas as sessões ativas deste usuário serão encerradas.</div><label>Nova senha<input name="password" type="password" required minlength="12" autocomplete="new-password"><small class="muted">Mínimo de 12 caracteres.</small></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-reset-pw">Salvar nova senha</button>`);
  $('#save-reset-pw').addEventListener('click',async()=>{const f=$('#reset-pw-form');if(!f.reportValidity())return;try{await post(`/api/admin/users/${u.id}/reset-password`,{password:new FormData(f).get('password')});closeModal();toast('Senha redefinida com sucesso.');}catch(e){toast(e.message,'error')}});
}
function newUserModal(){openModal('Criar usuário',`<form id="user-form" class="form-grid"><label>Nome completo<input name="full_name" required></label><label>Usuário<input name="username" required minlength="3"></label><label>Perfil<select name="role"><option value="operator">Operador</option><option value="admin">ADM</option></select></label><label>Senha inicial<input name="password" type="password" required minlength="12"><small class="muted">Mínimo de 12 caracteres.</small></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="create-user">Criar acesso</button>`);$('#create-user').addEventListener('click',async()=>{const f=$('#user-form');if(!f.reportValidity())return;const fd=new FormData(f);try{await post('/api/admin/users',Object.fromEntries(fd));closeModal();toast('Usuário criado.');renderUsers()}catch(e){toast(e.message,'error')}})}
async function renderIntegrations(){
  setActive('integrations');
  let importFile=null,importPreview=null,exportFile=null,exportPreview=null;
  setContent(`${pageHeading('ADMINISTRAÇÃO','Sincronização DBFTP','Importe com prévia e autorização ADM; o arquivo original não é sobrescrito.')}
    <div class="sync-explainer"><div><span class="sync-arrow">DBFTP -> CC</span><strong>Atualizar o Clichê Control</strong><small>O sistema compara o DBFTP recebido com o catálogo atual e mostra o que será criado, alterado ou enviado para revisão.</small></div><div><span class="sync-arrow">CC -> DBFTP</span><strong>Atualizar a cópia do DBFTP</strong><small>O sistema prepara uma cópia com localizações internas confirmadas e parceiros externos reconhecidos.</small></div></div>
    <div class="sync-grid">
      <section class="panel sync-panel"><div class="panel-head"><div><span class="step-tag">ETAPA A · ENTRADA</span><h2>DBFTP atualiza o Clichê Control</h2><p>Importação protegida com comparação prévia.</p></div>${badge('ADM','blue')}</div><div class="panel-body"><form id="dbftp-import" class="form-stack"><label>Selecione o DBFTP.xlsx<input type="file" name="file" accept=".xlsx" required></label><button class="btn btn-secondary" type="button" id="preview-import">① Analisar alterações</button></form><div id="import-preview" class="sync-result"><div class="empty-state">Escolha o arquivo para visualizar a comparação. Nenhum dado será alterado nesta etapa.</div></div></div></section>
      <section class="panel sync-panel"><div class="panel-head"><div><span class="step-tag">ETAPA B · SAÍDA</span><h2>Clichê Control atualiza o DBFTP</h2><p>Geração autorizada de uma nova cópia.</p></div>${badge('CÓPIA SEGURA','green')}</div><div class="panel-body"><form id="dbftp-export" class="form-stack"><label>Selecione o DBFTP que receberá as alterações<input type="file" name="file" accept=".xlsx" required></label><button class="btn btn-secondary" type="button" id="preview-export">① Analisar o que será atualizado</button></form><div id="export-preview" class="sync-result"><div class="empty-state">A prévia mostrará linhas atualizadas, endereços incluídos e registros que não podem ser alterados.</div></div></div></section>
    </div>
    <section class="panel sequence-source-panel"><div class="panel-head"><div><h2>Fonte auxiliar · Cliches.xlsx</h2><p>Importe a numeração de clichês sem confundir placas com pastas.</p></div></div><div class="panel-body"><form id="sequence-import" class="form-stack"><label>Arquivo Cliches.xlsx<input type="file" name="file" accept=".xlsx" required></label><button class="btn btn-secondary" type="submit">Importar numeração</button><div id="sequence-result"></div></form><div class="info-row"><span>Próximo número de clichê</span><strong id="plate-sequence-next">Consultando…</strong></div><button class="btn btn-ghost btn-small" id="reserve-plate-sequence">Reservar próximo número</button></div></section>
    <section class="panel" style="margin-top:16px"><div class="panel-head"><div><h2>Histórico de sincronizações</h2><p>Registro de cada arquivo analisado e efetivamente importado.</p></div></div><div id="import-history" class="panel-body"><div class="page-loading">Carregando…</div></div></section>`);

  const fileFrom=form=>form.querySelector('input[type=\"file\"]')?.files?.[0]||null;
  const previewCard=(kind,d)=>{
    const hash=esc((d.sha256||'').slice(0,16));
    if(kind==='import'){
      const values=[['Novos códigos',d.new_codes],['Dados técnicos alterados',d.changed_codes],['Dados técnicos iguais',d.unchanged_codes],['Grupos de códigos conflitantes',d.duplicate_conflict_groups],['Novas localizações',d.new_address_codes],['Localizações divergentes do cadastro',d.changed_address_codes],['Divergências resolvidas por INVENTÁRIO CLICHÊ',d.inventory_location_overrides_count],['Mudanças de ENDEREÇO para revisão ADM',d.manual_review_address_codes],['Endereços iguais',d.unchanged_address_codes],['Endereços sem classificação',d.unclassified_address_codes],['Linhas ENDEREÇO sem código · revisão',d.address_without_code_rows],['Linhas com endereço incompleto · revisão',d.incomplete_folder_address_rows],['Códigos com mais de um endereço',d.address_conflict_groups],['Sequências com locais divergentes',d.folder_sequence_location_conflicts],['Pastas existentes com local divergente',d.existing_folder_address_conflicts],['Conflitos no próprio INVENTÁRIO CLICHÊ',d.inventory_location_conflict_groups],['Linhas ENDEREÇO',d.address_rows],['Posições técnicas',d.technical_positions]];
      const rows=values.map(([k,v])=>`<div class="sync-metric"><span>${k}</span><strong>${Number(v||0).toLocaleString('pt-BR')}</strong></div>`).join('');
      const ids=d.identifier_diagnostics||{};
       const identifierValues=[['Códigos do item iniciados em 37 (registros da fonte)',ids.product_codes_37],['Códigos de corte iniciados em 47 (registros da fonte)',ids.cut_codes_47],['COBOLs compartilhados',ids.shared_cut_code_groups],['Códigos do item iniciados em 47 · conferir',ids.primary_codes_47],['Códigos de corte iniciados em 37 · conferir',ids.cut_codes_37_on_product_37],['Formato de corte distinto do observado · conferir',ids.cut_codes_47_format_anomalies],['Itens com COBOL divergente · conferir',ids.primary_codes_with_multiple_cut_codes],['Código de impressão divergente · conferir',ids.print_code_mismatches]];
      const identifierMetrics=identifierValues.map(([k,v])=>`<div class="sync-metric"><span>${k}</span><strong>${Number(v||0).toLocaleString('pt-BR')}</strong></div>`).join('');
      const identifierSamples=[
        ...(ids.sample_shared_cut_codes||[]).map(x=>`COBOL ${x.cut_code} compartilhado pelos itens ${x.product_codes.join(', ')}`),
         ...(ids.sample_primary_codes_47||[]).map(x=>`Código do item ${x.primary_code} iniciado em 47 · linhas ${x.rows.join(', ')}`),
        ...(ids.sample_cut_codes_37||[]).map(x=>`Item ${x.product_code} · COBOL ${x.cut_code} · linha ${x.row}`),
        ...(ids.sample_cut_codes_47_format_anomalies||[]).map(x=>`Item ${x.primary_code} · COBOL fora do padrão: ${x.cut_code} · linha ${x.row}`),
        ...(ids.sample_primary_codes_with_multiple_cut_codes||[]).map(x=>`Item ${x.primary_code} com COBOLs divergentes ${x.cut_codes.join(', ')} · linhas ${x.rows.join(', ')}`),
        ...(ids.sample_print_code_mismatches||[]).map(x=>`Item ${x.product_code} · CÓDIGO DE IMPRESSÃO ${x.print_code} · linha ${x.row}`)
      ].slice(0,20).map(esc).map(x=>`<li>${x}</li>`).join('');
       const identifierMarkup=ids.product_codes_37!==undefined?`<section class="page-note"><strong>Identificadores da origem</strong><p>${esc(ids.primary_code_role||'')} ${esc(ids.cut_code_role||'')}</p><p>${esc(ids.note||'')} Prefixos são observações dos arquivos analisados, não regras de validação nem um formato obrigatório.</p><div class="sync-metrics">${identifierMetrics}</div>${identifierSamples?`<details class="preview-details"><summary>Ver exceções e associações múltiplas</summary><ul>${identifierSamples}</ul></details>`:''}</section>`:'';
      const newCodeSamples=(d.sample_new_codes||[]).slice(0,12).map(code=>`<li><b class="mono">${esc(formatItemCode(code))}</b></li>`).join('');
      const conflictSamples=(d.sample_conflicts||[]).slice(0,8).map(x=>`<li><b class="mono">${esc(formatItemCode(x.code||''))}</b><span class="subtext">Linhas ${(x.rows||[]).map(esc).join(', ')} · ${esc(x.reason||'Revisão necessária')}</span></li>`).join('');
      const samples=(d.sample_changes||[]).slice(0,8).map(x=>`<li><b class="mono">${esc(formatItemCode(x.code))}</b> · ${esc(x.fields.join(', '))}</li>`).join('');
      const locLabel=loc=>!loc?'Sem endereço cadastrado':loc[0]==='internal'?`Pasta ${loc[1]} · ${loc[2]} ${loc[3]}`:loc[0]==='external'?`Externo · ${loc[1]}`:'Localização a revisar';
      const addressSamples=(d.sample_address_changes||[]).slice(0,8).map(x=>{const current=(x.current||[]).map(locLabel).join(' / ')||'Sem endereço cadastrado';return `<li><b class="mono">${esc(formatItemCode(x.code))}</b><span class="subtext">${esc(current)} -> ${esc(locLabel(x.incoming))}${x.kind==='changed_review'?' · revisão ADM':''}</span></li>`}).join('');
      const sequenceConflictSamples=(d.sample_folder_sequence_location_conflicts||[]).slice(0,100).map(x=>{const locations=(x.locations||[]).map(([cabinet,drawer])=>`${cabinet||'—'} ${drawer||'—'}`).join(' / ');const entries=(x.source_entries||[]).slice(0,6).map(entry=>`${formatItemCode(entry.code)} → ${(entry.location||[]).join(' ')} (linha ${entry.row})`).join(' · ');const more=Math.max(0,Number(x.entry_count||0)-Math.min(6,(x.source_entries||[]).length));return `<li><b class="mono">Seq. ${esc(x.sequence)}</b><span class="subtext">Locais da fonte: ${esc(locations)}</span>${entries?`<span class="subtext">Códigos/linhas: ${esc(entries)}${more?` · +${more} registro(s)`:''}</span>`:''}</li>`}).join('');
      const existingFolderConflictSamples=(d.sample_existing_folder_address_conflicts||[]).slice(0,100).map(x=>`<li><b class="mono">Seq. ${esc(x.sequence)}</b><span class="subtext">Cadastrado: ${esc((x.existing||[]).join(' '))} · ${esc(x.source||'ENDEREÇO')}: ${esc((x.incoming||[]).join(' '))}${x.source==='INVENTÁRIO CLICHÊ'?' · será aplicado e a conferência física será reaberta':''}</span></li>`).join('');
      const inventoryConflictSamples=(d.sample_inventory_location_conflicts||[]).slice(0,8).map(x=>x.kind==='sequence'?`<li><b class="mono">Sequência ${esc(x.sequence)}</b><span class="subtext">O próprio INVENTÁRIO CLICHÊ apresenta mais de um local: ${esc((x.locations||[]).map(v=>v.join(' ')).join(' / '))} · ${esc((x.codes||[]).join(', '))}</span></li>`:`<li><b class="mono">${esc(formatItemCode(x.code||''))}</b><span class="subtext">O próprio INVENTÁRIO CLICHÊ apresenta mais de um local: ${esc((x.locations||[]).map(v=>v.join(' ')).join(' / '))}</span></li>`).join('');
      const inventoryConflictMarkup=inventoryConflictSamples?`<details class="preview-details"><summary>Ver conflitos dentro do INVENTÁRIO CLICHÊ (${Number(d.inventory_location_conflict_groups||0)})</summary><ul>${inventoryConflictSamples}</ul></details>`:'';
      const codeAddressConflictSamples=(d.sample_address_conflicts||[]).slice(0,8).map(x=>{const entries=(x.source_entries||[]).slice(0,8).map(entry=>{const address=entry.address||[];const label=address[0]==='internal'?`Pasta ${address[1]} · armário ${address[2]||'—'} · gaveta ${address[3]||'—'}`:address[0]==='external'?`Externo · ${address[1]||'—'}`:`Não classificado · SEQ. ${address[1]||'—'} · armário ${address[2]||'—'} · gaveta ${address[3]||'—'}`;return `Linha ${entry.row}: ${label}`}).join(' · ');const more=Math.max(0,Number(x.entry_count||0)-Math.min(8,(x.source_entries||[]).length));return `<li><b class="mono">${esc(formatItemCode(x.code||''))}</b><span class="subtext">${esc(entries)}${more?` · +${more} registro(s)`:''}</span></li>`}).join('');
      const missingAddressCodeSamples=(d.sample_address_without_code_rows||[]).slice(0,8).map(x=>{const sourceCode=x.source_code?`Valor original "${x.source_code}"`:'CÓDIGO vazio';return `<li><b>${esc(sourceCode)}</b><span class="subtext">SEQ. ${esc(x.sequence||'—')} · Armário ${esc(x.cabinet||'—')} · Gaveta ${esc(x.drawer||'—')} · linha ${esc(x.row)}</span></li>`}).join('');
      const incompleteAddressSamples=(d.sample_incomplete_folder_addresses||[]).slice(0,8).map(x=>`<li><b class="mono">${esc(formatItemCode(x.code||''))}</b><span class="subtext">Seq. ${esc(x.sequence)} · Armário ${esc(x.cabinet||'—')} · Gaveta ${esc(x.drawer||'—')} · linha ${esc(x.row)}</span></li>`).join('');
      const newCodeMarkup=newCodeSamples?`<details class="preview-details"><summary>Ver códigos novos (${(d.sample_new_codes||[]).length} de ${Number(d.new_codes||0)})</summary><ul>${newCodeSamples}</ul></details>`:'';
      const conflictMarkup=conflictSamples?`<details class="preview-details"><summary>Ver conflitos de códigos (${(d.sample_conflicts||[]).length} de ${Number(d.duplicate_conflict_groups||0)})</summary><ul>${conflictSamples}</ul></details>`:'';
      const sequenceConflictTotal=Number(d.folder_sequence_location_conflicts||0)+Number(d.existing_folder_address_conflicts||0);
      const sequenceConflictSampleCount=Math.min(100,(d.sample_folder_sequence_location_conflicts||[]).length)+Math.min(100,(d.sample_existing_folder_address_conflicts||[]).length);
      const addressConflictMarkup=sequenceConflictSamples||existingFolderConflictSamples?`<details class="preview-details"><summary>Ver conflitos de sequência (${sequenceConflictSampleCount} de ${sequenceConflictTotal})</summary><ul>${sequenceConflictSamples}${existingFolderConflictSamples}</ul></details>`:'';
      const codeAddressConflictMarkup=codeAddressConflictSamples?`<details class="preview-details"><summary>Ver códigos com endereços divergentes (${(d.sample_address_conflicts||[]).length} de ${Number(d.address_conflict_groups||0)})</summary><ul>${codeAddressConflictSamples}</ul></details>`:'';
      const missingAddressCodeMarkup=missingAddressCodeSamples?`<details class="preview-details"><summary>Ver linhas ENDEREÇO sem código (${(d.sample_address_without_code_rows||[]).length} de ${Number(d.address_without_code_rows||0)})</summary><ul>${missingAddressCodeSamples}</ul></details>`:'';
      const incompleteAddressMarkup=incompleteAddressSamples?`<details class="preview-details"><summary>Ver endereços incompletos (${(d.sample_incomplete_folder_addresses||[]).length} de ${Number(d.incomplete_folder_address_rows||0)})</summary><ul>${incompleteAddressSamples}</ul></details>`:'';
      const hasSequenceConflicts=sequenceConflictTotal;
      return `<div class="preview-head"><strong>${esc(d.filename||'DBFTP.xlsx')}</strong>${badge(d.already_imported?'Já importado':'Prévia calculada',d.already_imported?'amber':'green')}<small>SHA-256: ${hash}…</small></div><div class="sync-metrics">${rows}</div>${identifierMarkup}${newCodeMarkup}${conflictMarkup}${samples?`<details class="preview-details"><summary>Ver exemplos de alterações técnicas (${d.sample_changes.length})</summary><ul>${samples}</ul></details>`:''}${addressSamples?`<details class="preview-details"><summary>Ver exemplos de alterações de endereço (${d.sample_address_changes.length})</summary><ul>${addressSamples}</ul></details>`:''}${addressConflictMarkup}${inventoryConflictMarkup}${codeAddressConflictMarkup}${missingAddressCodeMarkup}${incompleteAddressMarkup}${Number(d.address_conflict_groups||0)?`<div class="page-note warning-note">Há ${Number(d.address_conflict_groups)} código(s) associado(s) a mais de um endereço na fonte. As linhas são exibidas para revisão, sem escolha automática.</div>`:''}${Number(d.address_without_code_rows||0)?`<div class="page-note warning-note">Há ${Number(d.address_without_code_rows)} linha(s) sem um código de item válido. Os dados permanecem registrados na origem, mas não são associados a um item.</div>`:''}${Number(d.incomplete_folder_address_rows||0)?`<div class="page-note warning-note">Há ${Number(d.incomplete_folder_address_rows)} linha(s) com SEQ. numérica sem armário e/ou gaveta. Esses dados não formam uma localização completa e precisam ser conferidos na origem.</div>`:''}${Number(d.duplicate_conflict_groups||0)?`<div class="page-note warning-note">Há ${d.duplicate_conflict_groups} grupo(s) com códigos divergentes. As linhas serão preservadas para revisão, sem escolha automática.</div>`:''}${hasSequenceConflicts?`<div class="page-note warning-note">Há ${Number(d.folder_sequence_location_conflicts||0)} sequência(s) com endereços divergentes na fonte e ${Number(d.existing_folder_address_conflicts||0)} divergência(s) em pastas já cadastradas. Ambiguidades na própria fonte ficam bloqueadas; divergências de INVENTÁRIO CLICHÊ serão aplicadas com conferência física reaberta.</div>`:''}${Number(d.manual_review_address_codes||0)?`<div class="page-note warning-note">Há ${Number(d.manual_review_address_codes)} localização(ões) divergentes originadas apenas em ENDEREÇO; elas não serão movidas automaticamente e exigem revisão do ADM.</div>`:''}${Number(d.inventory_location_conflict_groups||0)?`<div class="page-note warning-note">Há ${Number(d.inventory_location_conflict_groups)} conflito(s) dentro do próprio INVENTÁRIO CLICHÊ. Esses casos permanecem bloqueados para evitar escolher uma localização sem evidência suficiente.</div>`:''}<label class="approval-check"><input type="checkbox" id="approve-import" ${d.already_imported?'disabled':''}><span><strong>Autorizo atualizar o Clichê Control com este arquivo.</strong><small>Esta ação grava a nova importação, mantém snapshots da origem e registra a autorização na auditoria.</small></span></label><button class="btn btn-primary btn-wide" id="apply-import" ${d.already_imported?'disabled':''}>② Autorizar e aplicar importação</button>${d.already_imported?'<div class="page-note">Este arquivo já foi importado. Nenhuma aplicação repetida será feita.</div>':''}`;
    }
    const updated=d.updated_inventory_rows??d.updated_rows??0;
    return `<div class="preview-head"><strong>${esc(d.filename||'DBFTP.xlsx')}</strong>${badge('Prévia calculada','green')}<small>SHA-256: ${hash}…</small></div><div class="sync-metrics"><div class="sync-metric"><span>Inventário atualizado</span><strong>${Number(updated).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Endereços estruturados alterados</span><strong>${Number(d.updated_address_rows||0).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Novas linhas ENDEREÇO</span><strong>${Number(d.appended_address_rows||0).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Linhas ENDEREÇO órfãs preservadas</span><strong>${Number(d.orphan_address_rows_preserved_count||0).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Linhas não alteradas por ambiguidade</span><strong>${Number(d.ambiguous_rows_count??d.ambiguous_count??0).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Códigos ausentes no DBFTP</span><strong>${Number(d.codes_missing_from_dbftp_skipped_count||0).toLocaleString('pt-BR')}</strong></div><div class="sync-metric"><span>Total não exportado</span><strong>${Number(d.not_exported_rows_count||0).toLocaleString('pt-BR')}</strong></div></div><div class="page-note">Somente pastas confirmadas pelo ADM e vínculos sem conflitos entram na cópia. Linhas originais ambíguas permanecem preservadas para revisão; fórmulas e dados não relacionados não são reescritos.</div>${Number(d.ambiguous_address_rows_skipped_count||0)?`<div class="page-note warning-note">Há ${Number(d.ambiguous_address_rows_skipped_count)} código(s) com mais de uma localização ou endereço ainda não confirmado; eles não foram alterados na cópia.</div>`:''}${Number(d.codes_missing_from_dbftp_skipped_count||0)?`<div class="page-note warning-note">Há ${Number(d.codes_missing_from_dbftp_skipped_count)} código(s) cadastrados apenas no Clichê Control; nenhuma linha ENDEREÇO nova foi criada para eles nesta cópia.</div>`:''}<label class="approval-check"><input type="checkbox" id="approve-export"><span><strong>Autorizo gerar a cópia atualizada do DBFTP.</strong><small>O original não será sobrescrito. Confira a cópia antes de substituir o arquivo oficial na rede.</small></span></label><button class="btn btn-primary btn-wide" id="apply-export">② Autorizar e baixar cópia atualizada</button>`;
  };
  $('#dbftp-import input[type=\"file\"]').addEventListener('change',()=>{importFile=fileFrom($('#dbftp-import'));importPreview=null;$('#import-preview').innerHTML='<div class="empty-state">Arquivo selecionado. Clique em Analisar alterações.</div>'});
  $('#preview-import').addEventListener('click',async()=>{
    importFile=fileFrom($('#dbftp-import'));if(!importFile)return toast('Selecione o DBFTP.xlsx.','error');
    const btn=$('#preview-import');btn.disabled=true;btn.textContent='Analisando arquivo…';
    try{const fd=new FormData();fd.append('file',importFile);importPreview=await api('/api/integrations/dbftp/preview',{method:'POST',body:fd});$('#import-preview').innerHTML=previewCard('import',importPreview);const approve=$('#approve-import');const apply=$('#apply-import');approve?.replaceWith(approve.cloneNode(true));apply?.replaceWith(apply.cloneNode(true));$('#approve-import')?.addEventListener('change',e=>$('#apply-import').disabled=!e.target.checked);$('#apply-import')?.addEventListener('click',applyImport);$('#apply-import')&&($('#apply-import').disabled=true);}
    catch(e){$('#import-preview').innerHTML=`<div class="page-note warning-note">${esc(e.message)}</div>`}finally{btn.disabled=false;btn.textContent='① Analisar alterações'}
  });
  async function applyImport(){
    if(!importFile||!importPreview||!$('#approve-import')?.checked)return toast('A autorização do ADM é obrigatória.','error');
    const btn=$('#apply-import');btn.disabled=true;btn.textContent='Aplicando importação…';
    try{const fd=new FormData();fd.append('file',importFile);const d=await api('/api/integrations/dbftp/import',{method:'POST',body:fd,headers:{'X-Sync-Approved-SHA256':importPreview.sha256}});$('#import-preview').innerHTML=`<div class="page-note">Importação autorizada e concluída. ${Number(d.unique_codes||0).toLocaleString('pt-BR')} códigos únicos, ${Number(d.issues||0).toLocaleString('pt-BR')} pendências de revisão. Lote #${d.batch_id}.</div>`;toast('DBFTP aplicado ao Clichê Control.');loadImportHistory();}
    catch(e){btn.disabled=false;btn.textContent='② Autorizar e aplicar importação';toast(e.message,'error')}
  }
  $('#dbftp-export input[type=\"file\"]').addEventListener('change',()=>{exportFile=fileFrom($('#dbftp-export'));exportPreview=null;$('#export-preview').innerHTML='<div class="empty-state">Arquivo selecionado. Clique em Analisar o que será atualizado.</div>'});
  $('#preview-export').addEventListener('click',async()=>{
    exportFile=fileFrom($('#dbftp-export'));if(!exportFile)return toast('Selecione o DBFTP atual.','error');
    const btn=$('#preview-export');btn.disabled=true;btn.textContent='Comparando localizações…';
    try{const fd=new FormData();fd.append('file',exportFile);exportPreview=await api('/api/integrations/dbftp/export-preview',{method:'POST',body:fd});$('#export-preview').innerHTML=previewCard('export',exportPreview);$('#apply-export').disabled=true;$('#approve-export').addEventListener('change',e=>$('#apply-export').disabled=!e.target.checked);$('#apply-export').addEventListener('click',applyExport)}
    catch(e){$('#export-preview').innerHTML=`<div class="page-note warning-note">${esc(e.message)}</div>`}finally{btn.disabled=false;btn.textContent='① Analisar o que será atualizado'}
  });
  async function applyExport(){
    if(!exportFile||!exportPreview||!$('#approve-export')?.checked)return toast('A autorização do ADM é obrigatória.','error');
    const btn=$('#apply-export');btn.disabled=true;btn.textContent='Gerando cópia autorizada…';
    try{const fd=new FormData();fd.append('file',exportFile);const response=await api('/api/integrations/dbftp/export-copy',{method:'POST',body:fd,headers:{'X-Sync-Approved-SHA256':exportPreview.sha256}});const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=response.headers.get('content-disposition')?.match(/filename="([^"]+)"/)?.[1]||'DBFTP_ATUALIZADO_CLICHE_CONTROL.xlsx';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);$('#export-preview').innerHTML=`<div class="page-note">Cópia autorizada e baixada. Inventário atualizado: ${response.headers.get('x-dbftp-updated-rows')}; linhas ambíguas preservadas sem alteração: ${response.headers.get('x-dbftp-ambiguous-rows')}. O arquivo de origem permanece intacto.</div>`;toast('Cópia aprovada do DBFTP baixada.');}
    catch(e){btn.disabled=false;btn.textContent='② Autorizar e baixar cópia atualizada';toast(e.message,'error')}
  }
  $('#sequence-import').addEventListener('submit',async e=>{e.preventDefault();const fd=new FormData(e.currentTarget);const b=$('button[type=submit]',e.currentTarget);b.disabled=true;b.textContent='Importando…';try{const d=await api('/api/integrations/cliches/import',{method:'POST',body:fd});$('#sequence-result').innerHTML=`<div class="page-note">${Number(d.rows_preserved||0).toLocaleString('pt-BR')} linhas preservadas · ${Number(d.numeric_unique||0).toLocaleString('pt-BR')} números únicos · maior número ${d.max_numeric_number??'—'} · próximo número ${d.next_number??'—'}.</div>`;toast('Numeração de clichês importada.');loadImportHistory()}catch(err){toast(err.message,'error')}finally{b.disabled=false;b.textContent='Importar numeração'}});
  api('/api/admin/sequence/plate').then(d=>{$('#plate-sequence-next').textContent=d.configured?d.next_value:'Não configurado'}).catch(()=>{});
  $('#reserve-plate-sequence').addEventListener('click',async()=>{try{const d=await post('/api/admin/sequence/plate/reserve',{});$('#plate-sequence-next').textContent=d.next_value;toast('Número ' + d.reserved_number + ' reservado.');try{await navigator.clipboard.writeText(String(d.reserved_number))}catch{}}catch(e){toast(e.message,'error')}});
  loadImportHistory();
}

async function loadImportHistory(){
  const box=$('#import-history');if(!box)return;
  try{const d=await api('/api/admin/imports?limit=30');const rows=d.imports.map(i=>`<tr><td>${fmtDate(i.created_at)}</td><td>${esc(i.source_kind==='dbftp'?'DBFTP':i.source_kind==='cliches'?'Cliches.xlsx':i.source_kind)}</td><td>${esc(i.filename)}</td><td>${Number(i.row_count).toLocaleString('pt-BR')}</td><td>${Number(i.conflict_count).toLocaleString('pt-BR')}</td><td>${esc(i.sha256.slice(0,12))}…</td></tr>`).join('');box.innerHTML=table(['DATA','FONTE','ARQUIVO','LINHAS','PENDÊNCIAS','SHA-256'],rows,'Nenhuma importação registrada.')}catch(e){box.innerHTML=`<div class="page-note">Não foi possível carregar o histórico: ${esc(e.message)}</div>`}
}

async function renderReviews(issueOffset=0,plateOffset=0){
  const pageSize=100;
  setActive('reviews');setContent('<div class="page-loading">Carregando pendências de conferência…</div>');
  const [d,issues]=await Promise.all([
    api(`/api/admin/reviews?limit=${pageSize}&offset=${plateOffset}`),
    api(`/api/admin/import-issues?limit=${pageSize}&offset=${issueOffset}&resolved=false`)
  ]);
  // Keep offsets valid after an item is resolved on the last page.
  const safeIssueOffset=issues.total>0?Math.min(issueOffset,Math.floor((issues.total-1)/pageSize)*pageSize):0;
  const safePlateOffset=d.total>0?Math.min(plateOffset,Math.floor((d.total-1)/pageSize)*pageSize):0;
  if(safeIssueOffset!==issueOffset||safePlateOffset!==plateOffset)return renderReviews(safeIssueOffset,safePlateOffset);
  const colorRows=d.plates.map(p=>{const canConfirmColor=!p.color||/cor|pantone|identificação/i.test(p.review_note||'');return `<tr><td><span class="mono">${esc(p.plate_code)}</span></td><td>${esc(p.color)}</td><td>${p.items.map(i=>esc(formatItemCode(i.code))).join(', ')}</td><td>${esc(p.review_note||'Conferência necessária')}</td><td>${canConfirmColor?`<button class="btn btn-primary btn-small" data-confirm-review="${p.id}">${/pantone/i.test(p.review_note||'')?'Conferir cor/Pantone':'Conferir cor'}</button>`:`<button class="btn btn-secondary btn-small" data-confirm-location="${p.id}">Resolver localização</button>`}</td></tr>`}).join('');
  const issueRows=issues.issues.map(i=>`<tr><td>${badge(i.severity,i.severity==='error'?'red':i.severity==='warning'?'amber':'blue')}</td><td><span class="mono">${esc(i.issue_type)}</span><span class="subtext">${esc(i.source_kind||'')}</span></td><td>${esc(i.source_sheet||'—')} · ${i.source_row_number??'—'}</td><td>${esc(i.message)}</td><td><button class="btn btn-secondary btn-small" data-resolve-issue="${i.id}">Registrar análise</button></td></tr>`).join('');
  const pager=(id,offset,total)=>{const first=total?offset+1:0,last=Math.min(offset+pageSize,total);return `<div class="panel-actions" style="display:flex;align-items:center;justify-content:flex-end;gap:10px;padding:12px 16px;flex-wrap:wrap"><span class="muted">${first.toLocaleString('pt-BR')}–${last.toLocaleString('pt-BR')} de ${total.toLocaleString('pt-BR')}</span><button class="btn btn-secondary btn-small" id="${id}-prev" ${offset<=0?'disabled':''}>Anterior</button><button class="btn btn-secondary btn-small" id="${id}-next" ${offset+pageSize>=total?'disabled':''}>Próxima</button></div>`};
  setContent(`${pageHeading('QUALIDADE DOS DADOS','Pendências e conferência','Revise divergências do DBFTP e confirme a existência física das placas.')}
    <section class="panel"><div class="panel-head"><div><h2>Conflitos da importação (${issues.total.toLocaleString('pt-BR')})</h2><p>Linhas originais, duplicidades, divergências de cor/endereço e referências que exigem revisão.</p></div></div>${table(['NÍVEL','TIPO','ORIGEM','DESCRIÇÃO','AÇÃO'],issueRows,'Nenhuma pendência de importação.')}${pager('issues',issueOffset,issues.total)}</section>
    <section class="panel" style="margin-top:16px"><div class="panel-head"><div><h2>Placas com revisão técnica (${d.total.toLocaleString('pt-BR')})</h2><p>Cor, identificação ou localização da placa precisa ser confirmada antes da liberação física.</p></div></div>${table(['PLACA','COR ATUAL','CÓDIGOS','MOTIVO','AÇÃO'],colorRows,'Nenhuma placa pendente de revisão.')}${pager('plates-review',plateOffset,d.total)}</section>`);
  $('#issues-prev')?.addEventListener('click',()=>renderReviews(Math.max(0,issueOffset-pageSize),plateOffset));
  $('#issues-next')?.addEventListener('click',()=>renderReviews(issueOffset+pageSize,plateOffset));
  $('#plates-review-prev')?.addEventListener('click',()=>renderReviews(issueOffset,Math.max(0,plateOffset-pageSize)));
  $('#plates-review-next')?.addEventListener('click',()=>renderReviews(issueOffset,plateOffset+pageSize));
  $$('[data-confirm-review]').forEach(b=>b.addEventListener('click',()=>{const p=d.plates.find(x=>x.id===Number(b.dataset.confirmReview));const needsPantone=/pantones divergentes/i.test(p.review_note||'');openModal(`Conferir dados técnicos · ${esc(p.plate_code)}`,`<form id="review-form" class="form-stack"><div class="page-note">Confira os dados na placa física e na ficha técnica. Esta ação encerra somente a revisão técnica; existência e localização físicas ainda precisam ser confirmadas separadamente.</div><label>Cor confirmada<input name="color" required minlength="2" value="${esc(p.color==='Cor pendente'?'':p.color)}"></label>${needsPantone?`<label>Pantone confirmado<input name="pantone" required minlength="2" value="${esc(p.pantone||'')}" placeholder="Código Pantone ou Sem Pantone"></label>`:''}</form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="confirm-review-save">Salvar conferência</button>`);$('#confirm-review-save').addEventListener('click',async()=>{const f=$('#review-form');if(!f.reportValidity())return;const fd=new FormData(f);const payload={color:fd.get('color')};if(needsPantone)payload.pantone=fd.get('pantone');try{await post(`/api/admin/plates/${p.id}/confirm-review`,payload);closeModal();toast('Dados técnicos conferidos; confirme também a existência física.');renderReviews(issueOffset,plateOffset)}catch(e){toast(e.message,'error')}})}));
  $$('[data-confirm-location]').forEach(b=>b.addEventListener('click',()=>{const p=d.plates.find(x=>x.id===Number(b.dataset.confirmLocation));openModal(`Resolver localização · ${esc(p.plate_code)}`,`<form id="location-review-form" class="form-stack"><div class="page-note">Os códigos associados apontam para endereços diferentes. Confira a placa física e informe a única pasta onde esta placa está guardada. Isso resolve a divergência de endereço, mas não confirma a existência física nem libera a placa.</div><label>Número da pasta conferida<input name="folder_sequence" type="number" min="1" required value="${p.folder_address?Number((p.folder_address.match(/^\d+/)||[])[0]||''):''}"></label><label>Justificativa da decisão<textarea name="resolution_note" required minlength="5" placeholder="Ex.: placa localizada fisicamente na pasta informada; demais referências serão revisadas."></textarea></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="confirm-location-save">Registrar pasta</button>`);$('#confirm-location-save').addEventListener('click',async()=>{const f=$('#location-review-form');if(!f.reportValidity())return;const fd=new FormData(f);try{await post(`/api/admin/plates/${p.id}/confirm-review`,{folder_sequence:fd.get('folder_sequence'),resolution_note:fd.get('resolution_note')});closeModal();toast('Endereço registrado. A conferência física continua pendente.');renderReviews(issueOffset,plateOffset)}catch(e){toast(e.message,'error')}})}));
  $$('[data-resolve-issue]').forEach(b=>b.addEventListener('click',()=>{const issue=issues.issues.find(x=>x.id===Number(b.dataset.resolveIssue));openModal(`Analisar pendência · ${esc(issue.issue_type)}`,`<div class="page-note"><b>${esc(issue.filename||'Fonte')}</b> · ${esc(issue.source_sheet||'')} · linha ${issue.source_row_number??'—'}<p>${esc(issue.message)}</p><pre style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(JSON.stringify(issue.details,null,2))}</pre></div><form id="issue-resolution" class="form-stack"><label>Decisão / justificativa registrada<textarea name="resolution_note" required minlength="5" placeholder="Explique o que foi conferido e qual decisão foi tomada. Esta ação não altera automaticamente os dados de origem."></textarea></label></form>`,`<button class="btn btn-secondary" data-close="true">Cancelar</button><button class="btn btn-primary" id="save-issue-resolution">Registrar análise</button>`);$('#save-issue-resolution').addEventListener('click',async()=>{const f=$('#issue-resolution');if(!f.reportValidity())return;try{await post(`/api/admin/import-issues/${issue.id}/resolve`,{resolution_note:new FormData(f).get('resolution_note')});closeModal();toast('Análise registrada na auditoria.');renderReviews(issueOffset,plateOffset)}catch(e){toast(e.message,'error')}})}));
}

async function renderAudit(){setActive('audit');setContent('<div class="page-loading">Carregando auditoria…</div>');const d=await api('/api/admin/audit?limit=400');const rows=d.events.map(e=>`<tr><td>${fmtDate(e.created_at)}</td><td>${esc(e.actor)}</td><td><span class="mono">${esc(e.action)}</span></td><td>${esc(e.entity_type)} ${e.entity_id??''}</td><td><code>${esc(JSON.stringify(e.details))}</code></td></tr>`).join('');setContent(`${pageHeading('GOVERNANÇA','Auditoria','Registro das alterações administrativas e movimentações críticas.')}${table(['DATA / HORA','USUÁRIO','AÇÃO','ENTIDADE','DETALHES'],rows,'Nenhum evento de auditoria.')}`)}
async function navigate(view) {
  const renderers = {
    dashboard: () => renderDashboard(),
    admin: () => renderAdminCenter(),
    register: () => renderRegister(registerSeedCode),
    consult: () => renderConsult(),
    search: () => renderConsult(),
    relationships: () => renderRelationships(),
    locator: () => renderLocator(),
    folders: () => renderFolders(),
    plates: () => renderPlates(),
    movements: () => renderMovements(),
    history: () => renderHistory(),
    appearance: () => renderAppearance(),
    users: () => renderUsers(),
    integrations: () => renderIntegrations(),
    reviews: () => renderReviews(),
    audit: () => renderAudit()
  };
  const render = renderers[view];
  if (!render) return;
  try {
    await render();
  } catch (error) {
    toast(error.message, 'error');
    setContent(`<div class="page-heading"><div><p class="eyebrow">ERRO AO CARREGAR</p><h1>Não foi possível abrir esta área</h1><p>${esc(error.message)}</p></div></div>`);
  }
}
function applyThemePreview(preferences) {
  const root = document.documentElement;
  const canMorph = typeof document.startViewTransition === 'function' &&
    root.classList.contains('fx-motion') && root.dataset.anim !== 'off' &&
    !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!canMorph) { applyPrefs(preferences); return; }
  try {
    const transition = document.startViewTransition(() => applyPrefs(preferences));
    transition.finished.catch(() => {});
  } catch {
    applyPrefs(preferences);
  }
}

function wirePrefsControls(){
  $('#pref-anim').value = userPrefs.animation_intensity;
  $('#pref-density').value = userPrefs.density;
  $('#pref-intensity').value = userPrefs.visual_intensity;
  $('#pref-accent').value = userPrefs.accent_color;
  $('#pref-primary').value = userPrefs.primary_color;
  $('#pref-glass').checked = userPrefs.glass_effects;
  $('#pref-depth').checked = userPrefs.gradients;
  $('#pref-motion').checked = userPrefs.motion_flair;
  $('#pref-bgfx').checked = userPrefs.background_effects;
  syncAppearancePreview(userPrefs);
  $$('.tg-card').forEach(card=>card.addEventListener('click',()=>{
    const previousTheme = userPrefs.theme;
    const previous = THEME_PALETTES[previousTheme] || THEME_PALETTES['industrial-command'];
    const legacyIndustrialDefaults = previousTheme === 'industrial-command';
    const next = THEME_PALETTES[card.dataset.themeCard];
    if (next) {
      if (userPrefs.primary_color.toLowerCase() === previous.primary || (legacyIndustrialDefaults && userPrefs.primary_color.toLowerCase() === '#f97316')) userPrefs.primary_color = next.primary;
      if (userPrefs.accent_color.toLowerCase() === previous.accent || (legacyIndustrialDefaults && userPrefs.accent_color.toLowerCase() === '#ffb020')) userPrefs.accent_color = next.accent;
      $('#pref-primary').value = userPrefs.primary_color;
      $('#pref-accent').value = userPrefs.accent_color;
    }
    userPrefs.theme = card.dataset.themeCard;
    applyThemePreview(userPrefs);
  }));
  $('#pref-anim').addEventListener('change',e=>{userPrefs.animation_intensity=e.target.value;applyPrefs(userPrefs)});
  $('#pref-density').addEventListener('change',e=>{userPrefs.density=e.target.value;applyPrefs(userPrefs)});
  $('#pref-intensity').addEventListener('change',e=>{userPrefs.visual_intensity=e.target.value;applyPrefs(userPrefs)});
  $('#pref-accent').addEventListener('input',e=>{userPrefs.accent_color=e.target.value;applyPrefs(userPrefs)});
  $('#pref-primary').addEventListener('input',e=>{userPrefs.primary_color=e.target.value;applyPrefs(userPrefs)});
  $('#pref-glass').addEventListener('change',e=>{userPrefs.glass_effects=e.target.checked;applyPrefs(userPrefs)});
  $('#pref-depth').addEventListener('change',e=>{userPrefs.gradients=e.target.checked;applyPrefs(userPrefs)});
  $('#pref-motion').addEventListener('change',e=>{userPrefs.motion_flair=e.target.checked;applyPrefs(userPrefs)});
  $('#pref-bgfx').addEventListener('change',e=>{userPrefs.background_effects=e.target.checked;applyPrefs(userPrefs)});
  $('#prefs-save').addEventListener('click',async()=>{
    try{
      const d = await api('/api/me/preferences',{method:'PUT',body:JSON.stringify(userPrefs)});
      userPrefs = normalizePrefs(d); savedPrefs = {...userPrefs}; applyPrefs(userPrefs);
      toast('Preferências salvas.');
    }catch(e){toast(e.message,'error')}
  });
  $('#prefs-cancel').addEventListener('click',()=>{
    userPrefs = {...savedPrefs}; applyPrefs(userPrefs); renderAppearance();
    toast('Alterações canceladas; preferências salvas restauradas.');
  });
  $('#prefs-reset').addEventListener('click',async()=>{
    userPrefs = {...PREF_DEFAULTS}; applyPrefs(userPrefs); renderAppearance();
    toast('Padrões restaurados nesta sessão. Use Salvar para persistir.');
  });
}
async function renderAppearance(){
  setActive('appearance');
  const cards = THEME_CATALOG.map(([key,name,desc])=>`
    <button type="button" class="tg-card ${userPrefs.theme===key?'selected':''}" data-theme-card="${key}" aria-pressed="${userPrefs.theme===key}" aria-label="Selecionar identidade visual ${esc(name)}">
      <span class="tg-thumb" data-theme="${key}">
        <span class="tg-side"><span class="tg-bar"></span><span class="tg-bar"></span><span class="tg-bar"></span><span class="tg-bar"></span></span>
        <span class="tg-main">
          <span class="tg-top"><span class="tg-bar"></span></span>
          <span class="tg-rows"><span class="tg-row"></span><span class="tg-row is-accent"></span><span class="tg-row"></span></span>
          <span class="tg-actions"><span class="tg-btn is-primary"></span><span class="tg-btn is-accent"></span><span class="tg-badge"></span></span>
        </span>
      </span>
      <span class="tg-name">${esc(name)}</span>
      <span class="tg-desc">${esc(desc)}</span>
      <span class="tg-check">${userPrefs.theme===key?'Tema em uso':'Selecionar tema'}</span>
    </button>`).join('');
  setContent(`${pageHeading('PREFERÊNCIAS','Aparência','Personalize a leitura do sistema para o seu posto: identidade, contraste, densidade e resposta visual ficam vinculados à sua conta.')}
  <section class="appearance-live-panel" aria-live="polite"><div class="appearance-live-signal"><span></span>PRÉVIA AO VIVO</div><div class="appearance-live-copy"><strong id="appearance-preview-title">Industrial Command</strong><span>Esta tela e a navegação refletem a escolha atual.</span></div><div id="appearance-preview-state" class="appearance-live-state">IDENTIDADE SALVA NA SUA CONTA</div></section>
  <section class="panel appearance-theme-panel"><div class="panel-head"><div><h2>Seis identidades de trabalho</h2><p>Composição, superfícies, navegação, dados e controles próprios para cada linguagem visual. Escolha uma opção para aplicar a prévia em toda a tela.</p></div></div><div class="panel-body"><div class="tg-grid">${cards}</div></div></section>
  <section class="panel" style="margin-top:var(--space-6)"><div class="panel-head"><div><h2>Cores da sua sessão</h2><p>Cor primária (ações principais) e cor de destaque (avisos e realces). Apenas hexadecimais validados pelo servidor são persistidos.</p></div></div><div class="panel-body pref-controls">
    <div class="form-grid">
      <label>Cor primária<input id="pref-primary" type="color" value="${esc(userPrefs.primary_color)}"><small class="muted">Hexadecimal validado ao salvar.</small></label>
      <label>Cor de destaque<input id="pref-accent" type="color" value="${esc(userPrefs.accent_color)}"><small class="muted">Hexadecimal validado ao salvar.</small></label>
    </div>
  </div></section>
  <section class="panel" style="margin-top:var(--space-6)"><div class="panel-head"><div><h2>Comportamento e forma</h2><p>Intensidade visual, densidade, animações e efeitos opcionais. Preferências conservadoras permanecem o padrão para máquinas modestas.</p></div></div><div class="panel-body pref-controls">
    <div class="form-grid">
      <label>Intensidade visual<select id="pref-intensity"><option value="muted">Discreta</option><option value="standard">Padrão</option><option value="vivid">Viva</option></select><small class="muted">Controla sombras e realces; nunca altera dados.</small></label>
      <label>Densidade da interface<select id="pref-density"><option value="compact">Compacta</option><option value="normal">Padrão</option><option value="relaxed">Ampla</option></select></label>
      <label>Intensidade das animações<select id="pref-anim"><option value="off">Desligadas</option><option value="subtle">Discretas</option><option value="normal">Normais</option></select><small class="muted">O sistema continua respeitando prefers-reduced-motion.</small></label>
    </div>
    <div class="form-grid">
      <label class="form-field inline">Efeitos de vidro<input id="pref-glass" type="checkbox" ${userPrefs.glass_effects?'checked':''}></label>
      <label class="form-field inline">Gradientes e profundidade<input id="pref-depth" type="checkbox" ${userPrefs.gradients?'checked':''}></label>
      <label class="form-field inline">Animações premium<input id="pref-motion" type="checkbox" ${userPrefs.motion_flair?'checked':''}></label>
      <label class="form-field inline">Efeitos de fundo<input id="pref-bgfx" type="checkbox" ${userPrefs.background_effects?'checked':''}></label>
    </div>
    <div class="pref-actions">
      <button class="btn btn-primary" id="prefs-save">Salvar preferências</button>
      <button class="btn btn-secondary" id="prefs-cancel">Cancelar alterações</button>
      <button class="btn btn-ghost" id="prefs-reset">Restaurar padrões</button>
    </div>
    <div class="page-note"><span class="note-icon">i</span><span>Preferências ficam na sua conta e são reaplicadas a cada login. O logout restaura a identidade padrão para o próximo usuário.</span></div>
  </div></section>`);
  wirePrefsControls();
}

function showLogin(){currentUser=null;resetPrefsVisual();$('#app-shell').classList.add('hidden');$('#login-screen').classList.remove('hidden');$('#login-form').reset();}
async function showApp(user, preferences){currentUser=user;$('#login-screen').classList.add('hidden');$('#app-shell').classList.remove('hidden');$('#user-name').textContent=user.full_name;$('#user-role').textContent=user.role==='admin'?'ADM':'Operador';$('#user-avatar').textContent=user.full_name.split(/\s+/).slice(0,2).map(x=>x[0]).join('').toUpperCase();$$('.admin-only').forEach(e=>e.classList.toggle('hidden',user.role!=='admin'));$('#today-label').textContent=new Intl.DateTimeFormat('pt-BR',{dateStyle:'full'}).format(new Date()).toUpperCase();userPrefs=normalizePrefs(preferences ?? await loadPrefs());savedPrefs={...userPrefs};applyPrefs(userPrefs);await navigate('dashboard');}

$('#login-form').addEventListener('submit',async e=>{e.preventDefault();const fd=new FormData(e.currentTarget);$('#login-error').textContent='';try{const d=await post('/api/auth/login',{username:fd.get('username'),password:fd.get('password')});await showApp(d.user,d.preferences)}catch(err){$('#login-error').textContent=err.message}});
$('#logout-btn').addEventListener('click',async()=>{try{await post('/api/auth/logout',{})}catch{}showLogin()});
$('#shortcuts-btn').addEventListener('click',showShortcutsModal);
$$('.nav-item').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.view)));
document.addEventListener('click',e=>{const go=e.target.closest('[data-go]');if(go)navigate(go.dataset.go)});
const runTopSearch=()=>{const q=$('#quick-search')?.value?.trim()||'';if(q)renderConsult(q);else navigate('consult')};
$('#quick-search-btn')?.addEventListener('click',runTopSearch);
$('#quick-search')?.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();runTopSearch()}});
$('#mobile-menu').addEventListener('click',()=>$('#sidebar').classList.toggle('open'));
$('.main-area')?.addEventListener('click',e=>{if(!e.target.closest('#mobile-menu')&&$('#sidebar')?.classList.contains('open'))$('#sidebar').classList.remove('open')});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#modal-root').innerHTML)closeModal()});
window.addEventListener('auth:expired',showLogin);
(async()=>{try{await api('/api/csrf');const d=await api('/api/auth/me');await showApp(d.user,d.preferences)}catch{showLogin()}})();
