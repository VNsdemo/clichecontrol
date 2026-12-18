import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { api, download, fmtCode, fmtDate, qs } from '../../services/api.ts';
import { DEFAULT_PREFS, THEME_NAMES, initials, labelAvailability, labelCustody, labelState, openItemCorrection, toneAvailability } from '../../shared/index.ts';
import { Badge, Button, Empty, Icon, Loading, PageTitle, Panel, Pager, SearchBox } from '../../components/ui/index.tsx';
import DataTable from '../../components/tables/DataTable.tsx';

export default function Catalog({apiCall,user,toast,openForm,openItem,initialQuery=''}) {
  const [q,setQ]=useState(initialQuery),[page,setPage]=useState(0),[reloadKey,setReloadKey]=useState(0),[data,setData]=useState(null),[loading,setLoading]=useState(false),[err,setErr]=useState('');
  const limit=50;
  useEffect(()=>{setQ(initialQuery);setPage(0);},[initialQuery]);
  useEffect(()=>{
    if(q.trim().length<2){setData(null);setLoading(false);setErr('');return;}
    let alive=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>{
      setLoading(true);setErr('');
      apiCall(`/api/catalog/lookup?${qs({q:q.trim(),limit,offset:page*limit})}`,{signal:controller.signal})
        .then(result=>{if(alive)setData(result);})
        .catch(error=>{if(alive&&error.name!=='AbortError')setErr(error.message);})
        .finally(()=>{if(alive)setLoading(false);});
    },230);
    return()=>{alive=false;clearTimeout(timer);controller.abort();};
  },[apiCall,q,page,reloadKey]);
  const admin=user.role==='admin';
  function editItem(item){return openItemCorrection(item,{apiCall,openForm,toast,onSaved:()=>{setReloadKey(v=>v+1);}});}

  return <><PageTitle view="consult" actions={<Badge tone="info">CATÁLOGO DBFTP + LOCALIZAÇÃO</Badge>}/><Panel title="Pesquisa por identidade técnica" sub="A busca não exige prefixo específico. Código, COBOL, impressão, GAR, descrição, projeto ou endereço."><SearchBox value={q} onChange={v=>{setQ(v);setPage(0);setErr('');}} placeholder="Código do item, COBOL, impressão, GAR, descrição ou pasta..."/><div className="cc-search-hints"><span>Exemplos: <b>37.546.5</b> · <b>COBOL</b> · <b>GAR</b> · <b>3031</b></span><span>Digite pelo menos 2 caracteres</span></div></Panel>{err&&<div className="cc-banner danger">{err}</div>}{q.trim().length<2?<div className="cc-search-start"><span>⌕</span><h2>Comece pelo identificador disponível</h2><p>O sistema procura nos campos técnicos e cruza com o endereço cadastrado, sem confundir localização com confirmação física.</p></div>:<Panel title={loading?'Consultando...':`${Number(data?.total||0).toLocaleString('pt-BR')} resultado(s)`} sub={`Pesquisa: ${q}`}><DataTable columns={[{key:'code',label:'CÓDIGO DO ITEM',render:r=><button className="cc-link-code" onClick={()=>openItem(r)}>{fmtCode(r.display_code||r.code)}</button>},{key:'description',label:'DESCRIÇÃO / REFERÊNCIAS',render:r=><div className="cc-cell-stack"><strong>{r.description||'Sem descrição'}</strong><small>COBOL {fmtCode(r.cut_code)} · IMP. {fmtCode(r.print_code)} · GAR {r.gar||'—'}</small></div>},{key:'display_location',label:'LOCALIZAÇÃO'},{key:'folder_sequence',label:'PASTA',render:r=>r.folder_sequence?`Pasta ${r.folder_sequence} · ${r.cabinet||''}/${r.drawer||''}`:'—'},{key:'current_state',label:'ESTADO',render:r=><Badge tone="info">{labelState(r.current_state)}</Badge>},{key:'source_conflict',label:'ORIGEM',render:r=><Badge tone={r.source_conflict?'warning':'good'}>{r.source_conflict?'Em revisão':'Sem conflito'}</Badge>},{key:'actions',label:'AÇÕES',render:r=><div className="cc-row-actions"><Button size="small" onClick={()=>openItem(r)}>Ficha</Button>{admin&&<Button size="small" onClick={()=>editItem(r)}>Corrigir</Button>}<Button size="small" onClick={()=>download('/api/localizador/pdf',{codes:[r.code]},`localizador_${r.code}.pdf`)}>PDF</Button></div>}]} rows={data?.items||[]} onRowSelect={openItem} empty="Nenhum item encontrado"/><Pager offset={page*limit} total={data?.total||0} limit={limit} onChange={v=>setPage(Math.floor(v/limit))}/></Panel>}</>;
}
