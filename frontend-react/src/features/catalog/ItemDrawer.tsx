import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { api, download, fmtCode, fmtDate, qs } from '../../services/api.ts';
import { DEFAULT_PREFS, THEME_NAMES, initials, labelAvailability, labelCustody, labelState, openItemCorrection, toneAvailability } from '../../shared/index.ts';
import { Badge, Button, Empty, Icon, Loading, PageTitle, Panel, Pager, SearchBox } from '../../components/ui/index.tsx';
import DataTable from '../../components/tables/DataTable.tsx';
import { drawerVariants, transitionFor } from '../../motion/system.ts';

export default function ItemDrawer({item,apiCall,user,onClose,toast,openForm,refresh}) {
  const code = item.code || item.item_code;
  const [details,setDetails]=useState(item),[history,setHistory]=useState(null),[relationships,setRelationships]=useState(null),[busy,setBusy]=useState(false);
  const request=useRef(null);
  const admin=user.role==='admin';
  const loadDetails=useCallback(async()=>{
    request.current?.abort();
    const controller=new AbortController();
    request.current=controller;
    setBusy(true);
    try {
      const [listed,h,r]=await Promise.all([
        apiCall(`/api/items?${qs({q:code,limit:10})}`,{signal:controller.signal}),
        apiCall(`/api/items/${encodeURIComponent(code)}/movements?limit=25`,{signal:controller.signal}),
        apiCall(`/api/items/${encodeURIComponent(code)}/relationships`,{signal:controller.signal})
      ]);
      if(controller.signal.aborted)return;
      const found=(listed.items||[]).find(row=>row.code===code)||{};
      setDetails({...item,...found,...(r.item||{}),code});
      setHistory(h);setRelationships(r);
    } catch(e) { if(e.name!=='AbortError'&&!controller.signal.aborted)toast(e.message,'error'); }
    finally { if(!controller.signal.aborted)setBusy(false); }
  },[apiCall,code,item,toast]);
  useEffect(()=>{loadDetails();return()=>request.current?.abort();},[loadDetails]);
  useEffect(()=>{const fn=e=>{if(e.key==='Escape')onClose();};window.addEventListener('keydown',fn);document.body.style.overflow='hidden';return()=>{window.removeEventListener('keydown',fn);document.body.style.overflow='';};},[onClose]);
  const current=details||item;
  function movement(){openForm(`Registrar estado do item · ${fmtCode(code)}`,[{name:'new_state',label:'Novo estado',type:'select',options:[{value:'received',label:'Recebido'},{value:'stored',label:'Guardado'},{value:'glued',label:'Colado'},{value:'in_machine',label:'Em máquina'},{value:'unglued',label:'Descolado'},{value:'other',label:'Outro'}]},{name:'op_number',label:'OP (opcional)'},{name:'notes',label:'Observação',type:'textarea',full:true}],{new_state:'stored',op_number:'',notes:''},async v=>{await apiCall(`/api/items/${encodeURIComponent(code)}/movements`,{method:'POST',body:{...v,op_number:v.op_number||null,notes:v.notes||null}});toast('Estado do item registrado.');await loadDetails();refresh?.();});}
  function edit(){openItemCorrection({...current,...item,code},{apiCall,openForm,toast,onSaved:loadDetails});}
  const pair=relationships?.pair;
  const pairItems=[pair?.front,pair?.reverse].filter(Boolean);
  return <motion.div className="cc-drawer-backdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} transition={transitionFor('subtle')} onMouseDown={e=>{if(e.target===e.currentTarget)onClose();}}><motion.aside className="cc-drawer" variants={drawerVariants} initial="initial" animate="enter" exit="exit" transition={transitionFor('normal')}>
    <header><div><span className="cc-eyebrow">FICHA OPERACIONAL</span><h2>{fmtCode(code)}</h2><p>{current.description||'Sem descrição cadastrada'}</p></div><button className="cc-close" onClick={onClose} aria-label="Fechar ficha">×</button></header>
    <div className="cc-drawer-actions"><Button variant="primary" onClick={movement}>Registrar estado</Button>{admin&&<Button onClick={edit}>Corrigir cadastro</Button>}<Button onClick={()=>download('/api/localizador/pdf',{codes:[code]},`localizador_${code}.pdf`)}>Localizador PDF</Button></div>
    {busy&&!history&&<Loading label="Carregando cadastro completo..."/>}
    <section><span className="cc-eyebrow">REFERÊNCIAS TÉCNICAS</span><div className="cc-detail-grid">{[['COBOL',current.cut_code],['IMPRESSÃO',current.print_code],['GAR',current.gar],['CÓDIGO ANTERIOR',current.previous_code],['PROJETO',current.project_code],['LADO',current.side],['TIPO',current.item_type],['CLIENTE',current.client],['FORNECEDOR',current.supplier],['STATUS DBFTP',current.source_status],['SITUAÇÃO DBFTP',current.source_situation],['MÁQUINA',current.machine_location]].map(([l,v])=><div key={l}><small>{l}</small><strong>{v||'—'}</strong></div>)}</div></section>
    <section><span className="cc-eyebrow">LOCALIZAÇÃO E ESTADO</span><div className="cc-location-panel"><strong>{current.display_location||current.location||'Sem localização cadastrada'}</strong><span>{current.folder_sequence?`Pasta ${current.folder_sequence} · Armário ${current.cabinet||'—'} · Gaveta ${current.drawer||'—'}`:'Sem pasta vinculada'}</span><Badge tone={current.folder_physical_verified?'good':'warning'}>{current.folder_physical_verified?'Endereço conferido':'Conferência pendente'}</Badge></div><div className="cc-detail-grid"><div><small>ESTADO DO ITEM</small><strong>{labelState(history?.current_state||current.current_state)}</strong></div><div><small>LOCAL EXTERNO</small><strong>{current.external_location||'—'}</strong></div><div><small>ORIGEM DBFTP</small><strong>{current.source_conflict?'Em revisão':'Sem conflito'}</strong></div></div></section>
    {pair&&<section><span className="cc-eyebrow">PAR FRENTE / VERSO</span><div className="cc-pair-grid">{pairItems.map(part=><article key={part.code}><small>{part.side==='frente'?'FRENTE':'VERSO'}</small><b>{fmtCode(part.display_code||part.code)}</b><span>{part.location||part.folder_address||'Sem localização'}</span>{part.external_location&&<Badge tone="warning">{part.external_location}</Badge>}</article>)}</div><p className="cc-helper">{pair.label}</p></section>}
    <section><span className="cc-eyebrow">PLACAS FÍSICAS VINCULADAS</span>{(relationships?.plates||[]).length?<div className="cc-related-plates">{relationships.plates.map(plate=><article key={plate.id}><div><b className="cc-mono">{plate.plate_code}</b><span>{plate.color} · {plate.pantone||'Sem Pantone'}</span></div><div><Badge tone={toneAvailability(plate.availability)}>{labelAvailability(plate.availability)}</Badge><Badge tone={plate.physical_verified?'good':'warning'}>{plate.physical_verified?'Conferida':'Sem conferência'}</Badge></div><small>{labelCustody(plate.custody)} · {plate.location}</small>{plate.shared_with?.length>0&&<small>Compartilhada com: {plate.shared_with.map(x=>fmtCode(x.code)).join(', ')}</small>}</article>)}</div>:<Empty title="Nenhuma placa vinculada" desc="O vínculo técnico aparece aqui quando existir uma relação física ativa."/>}</section>
    <section><span className="cc-eyebrow">HISTÓRICO DO ITEM</span>{!history?<Loading label="Carregando eventos..."/>:(history.events||[]).length?<div className="cc-timeline">{history.events.map(e=><article key={e.id}><i/><div><strong>{labelState(e.previous_state)} → {labelState(e.new_state)}</strong><p>{e.folder_address||e.location||'Sem endereço'} · OP {e.op_number||'—'}</p><small>{e.actor||'—'} · {fmtDate(e.created_at)}</small>{e.notes&&<small>{e.notes}</small>}</div></article>)}</div>:<Empty title="Sem movimentações registradas"/>}</section>
    <footer><Button onClick={onClose}>Fechar ficha</Button><Button onClick={loadDetails} disabled={busy}>Atualizar ficha</Button></footer>
  </motion.aside></motion.div>;
}
