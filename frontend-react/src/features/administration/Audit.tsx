import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { api, download, fmtCode, fmtDate, qs } from '../../services/api.ts';
import { DEFAULT_PREFS, THEME_NAMES, initials, labelAvailability, labelCustody, labelState, openItemCorrection, toneAvailability } from '../../shared/index.ts';
import { Badge, Button, Empty, Icon, Loading, PageTitle, Panel, Pager, SearchBox } from '../../components/ui/index.tsx';
import DataTable from '../../components/tables/DataTable.tsx';

export default function Audit({apiCall,toast}) { const [events,setEvents]=useState([]),[busy,setBusy]=useState(false);useEffect(()=>{setBusy(true);apiCall('/api/admin/audit?limit=500').then(d=>setEvents(d.events||[])).catch(e=>toast(e.message,'error')).finally(()=>setBusy(false));},[]);return <><PageTitle view="audit"/><Panel title={`${events.length} evento(s) recentes`} sub="Auditoria das alterações administrativas, importações e operações críticas.">{busy?<Loading/>:<DataTable searchable pageSize={50} columnVisibility columns={[{key:'created_at',label:'DATA / HORA',render:r=>fmtDate(r.created_at)},{key:'actor',label:'USUÁRIO'},{key:'action',label:'AÇÃO',render:r=><b className="cc-mono">{r.action}</b>},{key:'entity_type',label:'ENTIDADE',render:r=>`${r.entity_type||'—'} ${r.entity_id??''}`},{key:'details',label:'DETALHES',render:r=><details><summary>Ver detalhes</summary><pre>{JSON.stringify(r.details||{},null,2)}</pre></details>}]} rows={events} empty="Nenhum evento de auditoria."/>}</Panel></>; }
