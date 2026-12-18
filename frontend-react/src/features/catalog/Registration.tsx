import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { api, download, fmtCode, fmtDate, qs } from '../../services/api.ts';
import { DEFAULT_PREFS, THEME_NAMES, initials, labelAvailability, labelCustody, labelState, openItemCorrection, toneAvailability } from '../../shared/index.ts';
import { Badge, Button, Empty, Icon, Loading, PageTitle, Panel, Pager, SearchBox } from '../../components/ui/index.tsx';
import DataTable from '../../components/tables/DataTable.tsx';
import Denied from '../../components/layout/Denied.tsx';

export default function Register({apiCall,user,toast,openForm,openItem,go}) {
  const admin=user.role==='admin';
  const [mode,setMode]=useState('create');
  const [sequence,setSequence]=useState('');
  const [cabinet,setCabinet]=useState('');
  const [drawer,setDrawer]=useState('');
  const [notes,setNotes]=useState('');
  const [codesText,setCodesText]=useState('');
  const [folderQuery,setFolderQuery]=useState('');
  const [folders,setFolders]=useState([]);
  const [folderId,setFolderId]=useState('');
  const [sequenceInfo,setSequenceInfo]=useState<any>(null);
  const [itemQuery,setItemQuery]=useState('');
  const [items,setItems]=useState([]);
  const [itemReload,setItemReload]=useState(0);
  const [preview,setPreview]=useState(null);
  const [loading,setLoading]=useState(false);
  const [saving,setSaving]=useState(false);
  const requestId=useRef(0);
  const codes=useMemo(()=>[...new Set(codesText.split(/[\\s,;]+/).map(x=>x.trim().toUpperCase()).filter(Boolean))], [codesText]);

  const loadFolders=useCallback(async(query='')=>{
    setLoading(true);
    try {
      const result=await apiCall(`/api/folders?${qs({q:query,limit:200,offset:0})}`);
      setFolders(result.folders||[]);
    } catch(error) { toast(error.message,'error'); }
    finally { setLoading(false); }
  },[apiCall,toast]);

  useEffect(()=>{
    if(!admin)return;
    apiCall('/api/admin/sequence/folder').then(setSequenceInfo).catch(()=>setSequenceInfo(null));
    loadFolders();
  },[admin,apiCall,loadFolders]);

  useEffect(()=>{
    if(!admin||itemQuery.trim().length<2){setItems([]);return;}
    let alive=true;
    const timer=setTimeout(()=>apiCall(`/api/catalog/lookup?${qs({q:itemQuery.trim(),limit:20})}`).then(result=>alive&&setItems(result.items||[])).catch(error=>alive&&toast(error.message,'error')),240);
    return ()=>{alive=false;clearTimeout(timer);};
  },[admin,itemQuery,itemReload,apiCall,toast]);

  function editCatalogItem(item){
    return openItemCorrection(item,{apiCall,openForm,toast,onSaved:()=>setItemReload(value=>value+1)});
  }

  useEffect(()=>{
    if(!admin||mode==='edit'||codes.length===0){setPreview(null);return;}
    const current=++requestId.current;
    const timer=setTimeout(async()=>{
      try {
        const result=await apiCall('/api/folders/resolve-codes',{method:'POST',body:{codes}});
        if(current===requestId.current)setPreview(result);
      } catch(error) {
        if(current===requestId.current)setPreview({error:error.message});
      }
    },320);
    return ()=>clearTimeout(timer);
  },[admin,mode,codes.join('|'),apiCall]);

  useEffect(()=>{
    if(!folderId||mode==='create')return;
    let alive=true;
    apiCall(`/api/folders/${folderId}`).then(folder=>{
      if(!alive)return;
      setCabinet(folder.cabinet||'');setDrawer(folder.drawer||'');setNotes(folder.notes||'');
    }).catch(error=>toast(error.message,'error'));
    return ()=>{alive=false;};
  },[folderId,mode,apiCall,toast]);

  function changeMode(next){
    setMode(next);setPreview(null);setFolderId('');setFolderQuery('');setCodesText('');setCabinet('');setDrawer('');setNotes('');setSequence('');
    if(next!=='create')loadFolders();
  }

  async function submit(e){
    e.preventDefault();
    if(!admin)return;
    setSaving(true);
    try {
      if(mode==='create'){
        if(codes.length===0)throw new Error('Informe ao menos um código para identificar o jogo.');
        if(preview?.error)throw new Error('Não foi possível validar os códigos. Corrija a consulta antes de cadastrar.');
        if((preview?.items||[]).some(item=>item.source_conflict))throw new Error('Há conflito no DBFTP. Resolva a revisão antes de criar a pasta.');
        const payload:any={cabinet,drawer,item_codes:codes,notes:notes||null};
        if(sequence.trim())payload.sequence_number=Number(sequence);
        const result=await apiCall('/api/folders',{method:'POST',body:payload});
        toast(`Pasta ${result.sequence_number} criada com ${result.codes?.length||codes.length} código(s).`);
        go('folders');
      } else if(mode==='add'){
        if(!folderId)throw new Error('Selecione a pasta de destino.');
        if(codes.length===0)throw new Error('Informe os códigos que deseja vincular.');
        if(preview?.error)throw new Error('Não foi possível validar os códigos. Corrija a consulta antes de vincular.');
        if((preview?.items||[]).some(item=>item.source_conflict))throw new Error('Há conflito no DBFTP. Resolva a revisão antes de vincular.');
        const result=await apiCall(`/api/folders/${folderId}/items/batch`,{method:'POST',body:{codes}});
        toast(`${result.inserted_count||0} novo(s) código(s) vinculado(s) à pasta ${result.folder?.sequence_number||''}.`);
        go('folders');
      } else {
        if(!folderId)throw new Error('Selecione a pasta que deseja editar.');
        if(!cabinet.trim()||!drawer.trim())throw new Error('Armário e gaveta são obrigatórios.');
        await apiCall(`/api/folders/${folderId}`,{method:'PATCH',body:{cabinet,drawer,notes:notes||null}});
        toast('Endereço atualizado. A conferência física será invalidada se o endereço mudou.');
        go('folders');
      }
    } catch(error) { toast(error.message,'error'); }
    finally { setSaving(false); }
  }

  if(!admin)return <Denied/>;
  const selectedFolder=folders.find(folder=>String(folder.id)===String(folderId));
  return <>
    <PageTitle view="register" actions={<Badge tone="warning">SOMENTE ADM</Badge>}/>
    <div className="cc-two-col cc-register-grid">
      <Panel title="Cadastro e gestão de endereços" sub="Crie jogos, vincule novos códigos ou atualize um endereço físico.">
        <form className="cc-form-stack" onSubmit={submit}>
          <label className="cc-field"><span>O que deseja fazer?</span>
            <select value={mode} onChange={event=>changeMode(event.target.value)}>
              <option value="create">Cadastrar nova pasta / jogo</option>
              <option value="add">Vincular códigos a uma pasta existente</option>
              <option value="edit">Editar endereço de uma pasta</option>
            </select>
          </label>

          {mode!=='create'&&<>
            <label className="cc-field"><span>Localizar pasta por sequência, armário, gaveta ou código</span>
              <input value={folderQuery} onChange={event=>{setFolderQuery(event.target.value);}} onKeyDown={event=>{if(event.key==='Enter'){event.preventDefault();loadFolders(folderQuery);}}} placeholder="Ex.: 3031, D/4 ou 37.546.5"/>
            </label>
            <div className="cc-row-actions"><Button onClick={()=>loadFolders(folderQuery)} disabled={loading}>{loading?'Buscando…':'Buscar pasta'}</Button><span className="cc-helper">{folders.length} resultado(s) carregado(s)</span></div>
            <label className="cc-field"><span>Pasta de destino</span>
              <select required value={folderId} onChange={event=>setFolderId(event.target.value)}>
                <option value="">Selecione uma pasta</option>
                {folders.map(folder=><option key={folder.id} value={folder.id}>{folder.sequence_number} · Armário {folder.cabinet} · Gaveta {folder.drawer} · {folder.codes?.length||0} código(s)</option>)}
              </select>
            </label>
            {selectedFolder&&<div className="cc-note"><b>i</b><span>Endereço atual: <strong>{selectedFolder.address}</strong> · {selectedFolder.codes?.length||0} código(s). {selectedFolder.physical_verified?'Endereço conferido.':'Endereço ainda não conferido.'}</span></div>}
          </>}

          {mode!=='edit'&&<>
            <label className="cc-field"><span>Código(s) do item no DBFTP</span>
              <textarea rows={4} required value={codesText} onChange={event=>setCodesText(event.target.value)} placeholder="37.546.5, 37.546.5A..."/>
              <small>Separe por vírgula, ponto e vírgula ou quebra de linha. A prévia identifica pares frente/verso e conjuntos de placas compartilhadas.</small>
            </label>
            {preview&&<div className={`cc-preview-card ${preview.error?'has-error':''}`}>
              <div className="cc-preview-head"><strong>Prévia de vínculos</strong><Badge tone={preview.error?'danger':'info'}>{preview.error?'Consulta não concluída':`${preview.items?.length||0} código(s) resolvido(s)`}</Badge></div>
              {preview.error?<div className="cc-banner danger">{preview.error}</div>:<>
                <div className="cc-preview-stats"><div><small>Códigos resolvidos</small><b>{preview.items?.length||0}</b></div><div><small>Grupos com placas compartilhadas</small><b>{preview.shared_plate_groups?.length||0}</b></div></div>
                <div className="cc-preview-list">{(preview.items||[]).map(item=><div key={item.code}><b>{fmtCode(item.display_code||item.code)}</b><span>{item.requested?'Informado':'Incluído por relação confirmada'}{item.gar?` · GAR ${item.gar}`:''}{item.cut_code?` · COBOL ${fmtCode(item.cut_code)}`:''}</span>{item.source_conflict&&<Badge tone="danger">Conflito DBFTP</Badge>}</div>)}</div>
                {(preview.shared_plate_groups||[]).map((group,index)=><div className="cc-shared-group" key={index}><strong>{group.codes.map(fmtCode).join(' + ')}</strong><small>{(group.plates||[]).map(plate=>`${plate.plate_code} · ${plate.color||'cor pendente'}`).join(' / ')}</small></div>)}
                <small className="cc-helper">A relação técnica não confirma presença física da placa. Sobreposição parcial não mistura jogos.</small>
              </>}
            </div>}
          </>}

          {mode==='create'&&<>
            <div className="cc-form-grid">
              <label className="cc-field"><span>Número da pasta</span><input type="number" min="1" value={sequence} onChange={event=>setSequence(event.target.value)} placeholder={sequenceInfo?.configured?String(sequenceInfo.next_value):'Informe manualmente'}/><small>{sequenceInfo?.configured?`Próxima sequência sugerida: ${sequenceInfo.next_value}. Vazio usa o automático.`:'O contador precisa estar configurado ou receber número manual.'}</small></label>
              <label className="cc-field"><span>Armário</span><input required value={cabinet} onChange={event=>setCabinet(event.target.value)} placeholder="D"/></label>
              <label className="cc-field"><span>Gaveta</span><input required value={drawer} onChange={event=>setDrawer(event.target.value)} placeholder="4"/></label>
              <label className="cc-field full"><span>Observações</span><textarea rows={2} value={notes} onChange={event=>setNotes(event.target.value)}/></label>
            </div>
          </>}
          {mode==='edit'&&<div className="cc-form-grid"><label className="cc-field"><span>Armário atualizado</span><input required value={cabinet} onChange={event=>setCabinet(event.target.value)} placeholder="D"/></label><label className="cc-field"><span>Gaveta atualizada</span><input required value={drawer} onChange={event=>setDrawer(event.target.value)} placeholder="4"/></label><label className="cc-field full"><span>Observações</span><textarea rows={2} value={notes} onChange={event=>setNotes(event.target.value)}/></label></div>}
          <div className="cc-row-actions"><Button type="submit" variant="primary" disabled={saving||loading}>{saving?'Salvando…':mode==='create'?'Criar pasta':mode==='add'?'Vincular códigos':'Salvar endereço'}</Button>{mode!=='create'&&<Button onClick={()=>changeMode('create')}>Nova pasta</Button>}</div>
        </form>
      </Panel>
      <Panel title="Regras de cadastro" sub="Os dados de origem, vínculos técnicos e conferência física são conceitos separados.">
        <div className="cc-rule-list"><div><span>Identidade do jogo</span><strong>Sequência · Armário · Gaveta</strong></div><div><span>Frente / verso</span><strong>Sem A / com sufixo A quando confirmado</strong></div><div><span>Local externo</span><strong>Ethos ou KromiaLabel, somente frente</strong></div><div><span>Placas físicas</span><strong>Vínculo individual por código e posição</strong></div><div><span>Conferência</span><strong>Endereço da pasta e placa são separados</strong></div></div>
        <div className="cc-note"><b>!</b><span>O endereço importado do DBFTP é uma referência da origem; não comprova custódia física. Conflitos de origem devem ser resolvidos antes do vínculo.</span></div>
        <div className="cc-note"><b>i</b><span>Para ver placas e códigos já associados, abra a tela <button className="cc-inline-action" type="button" onClick={()=>go('folders')}>Pastas e jogos</button>.</span></div>
      </Panel>
    </div>
    <Panel title="Correção do cadastro técnico" sub="Localize o item e abra a ficha de correção auditada. Campos vazios não são apagados sem ação explícita.">
      <SearchBox value={itemQuery} onChange={setItemQuery} placeholder="Código, COBOL, impressão, GAR ou descrição..."/>
      <DataTable columns={[{key:'code',label:'ITEM',render:item=><b className="cc-link-code">{fmtCode(item.display_code||item.code)}</b>},{key:'description',label:'DESCRIÇÃO'},{key:'cut_code',label:'COBOL',render:item=>fmtCode(item.cut_code)},{key:'gar',label:'GAR'},{key:'display_location',label:'LOCALIZAÇÃO'},{key:'actions',label:'AÇÃO',render:item=><div className="cc-row-actions"><Button size="small" onClick={()=>openItem(item)}>Ficha</Button><Button size="small" variant="primary" onClick={()=>editCatalogItem(item)}>Corrigir cadastro</Button></div>}]} rows={items} empty="Digite pelo menos dois caracteres para localizar itens."/>
    </Panel>
  </>;
}
