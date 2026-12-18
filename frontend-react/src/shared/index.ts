import { fmtCode, qs } from '../services/api.ts';
export { THEMES, THEME_NAMES, resolveThemeKey } from './themes.ts';
export const DEFAULT_PREFS = {
  theme:'industrial-command', animation_intensity:'subtle', glass_effects:false, accent_color:'#ffb020', primary_color:'#f97316',
  density:'normal', visual_intensity:'standard', gradients:false, motion_flair:false, background_effects:false
};
const CORRECTION_FIELDS = [
  ['description','Descrição','textarea'], ['cut_code','COBOL','text'], ['print_code','Código de impressão','text'],
  ['gar','GAR','text'], ['client','Cliente','text'], ['supplier','Fornecedor','text'], ['previous_code','Código anterior','text'],
  ['project_code','Projeto','text'], ['item_type','Tipo do item','text'], ['source_status','Status DBFTP','text'],
  ['source_situation','Situação DBFTP','text'], ['machine_location','Máquina / equipamento interno','text']
];
export function labelState(v) { return ({received:'Recebido',stored:'Guardado',glued:'Colado',in_machine:'Em máquina',unglued:'Descolado',other:'Outro'})[v] || v || 'Sem movimentação'; }

export function labelCustody(v) { return ({in_folder:'Na pasta',with_clicheria:'Na Clicheria',external:'Externo',unknown:'Sem conferência',discarded:'Descartada'})[v] || v || '—'; }

export function labelAvailability(v) { return ({available:'Disponível',damaged:'Danificada',unverified:'Sem conferência',discarded:'Descartada'})[v] || v || '—'; }

export function toneAvailability(v) { return v==='available'?'good':v==='damaged'?'danger':v==='unverified'?'warning':'neutral'; }

export function initials(name='Usuário') { return name.split(/\s+/).filter(Boolean).slice(0,2).map(x=>x[0]).join('').toUpperCase() || 'U'; }

export async function loadFullItem(item, apiCall) {
  const code = item.code || item.item_code;
  const [listed, relationships] = await Promise.all([
    apiCall(`/api/items?${qs({q:code,limit:10})}`),
    apiCall(`/api/items/${encodeURIComponent(code)}/relationships`)
  ]);
  const source = (listed.items || []).find(row => row.code === code) || {};
  return { ...item, ...source, ...(relationships.item || {}), code, manual_overrides:relationships.item?.manual_overrides || [] };
}

export async function openItemCorrection(item, {apiCall, openForm, toast, onSaved}) {
  const code = item.code || item.item_code;
  try {
    const full = await loadFullItem(item, apiCall);
    const overrides = new Map<string, any>((full.manual_overrides || []).map((row:any):[string,any] => [String(row.field), row]));
    const fields:any[] = CORRECTION_FIELDS.flatMap(([name,label,type]) => {
      const entry:any[] = [{name,label,type,full:name==='description',rows:3}];
      const override = overrides.get(name);
      if (override) entry.push({name:`revert_${name}`,label:override.source_tracked ? `Restaurar valor original do DBFTP (${override.source_value || 'vazio'})` : 'Remover correção manual',type:'checkbox',full:true});
      return entry;
    });
    fields.push({name:'reason',label:'Justificativa (mínimo 5 caracteres)',type:'textarea',required:true,minLength:5,full:true});
    const initial = Object.fromEntries(CORRECTION_FIELDS.map(([name]) => [name, full[name] ?? '']));
    initial.reason = '';
    for (const [name] of CORRECTION_FIELDS) if (overrides.has(name)) initial[`revert_${name}`] = false;
    openForm(`Correção manual · ${fmtCode(code)}`, fields, initial, async values => {
      const clearFields = CORRECTION_FIELDS.map(([name]) => name).filter(name => values[`revert_${name}`]);
      const payload = {reason:String(values.reason || '').trim(), clear_fields:clearFields};
      for (const [name] of CORRECTION_FIELDS) {
        if (clearFields.includes(name)) continue;
        const current = String(full[name] ?? '');
        const next = String(values[name] ?? '').trim();
        if (next !== current) payload[name] = next || null;
      }
      if (Object.keys(payload).length === 2 && clearFields.length === 0) throw new Error('Nenhuma informação foi alterada.');
      const result = await apiCall(`/api/items/${encodeURIComponent(code)}`, {method:'PATCH', body:payload});
      toast(`${(result.updated_fields || []).length} campo(s) corrigido(s) e auditado(s).`);
      await onSaved?.();
    }, {note:'Campos em branco podem ser removidos somente quando você confirma a alteração. Correções manuais ficam auditadas e não sobrescrevem a origem DBFTP durante sincronizações.'});
  } catch (error) {
    toast(error.message, 'error');
  }
}
