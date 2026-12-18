import React, { useEffect } from 'react';
import { motion } from 'motion/react';
import { Badge, Button, Empty, Loading, Panel } from '../ui/index.tsx';
import { fmtDate } from '../../services/api.ts';
import { labelCustody } from '../../shared/index.ts';
import { modalVariants, transitionFor } from '../../motion/system.ts';
export default function ReadOnlyModal({detail,onClose}) {
  useEffect(()=>{const close=e=>{if(e.key==='Escape')onClose();};window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close);},[onClose]);
  const data=detail.data||{};
  const plateHistory=Array.isArray(data.movements)||Array.isArray(data.defects)||Array.isArray(data.versions);
  return <motion.div className="cc-modal-backdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} transition={transitionFor('subtle')} onMouseDown={e=>{if(e.target===e.currentTarget)onClose();}}><motion.div className="cc-modal cc-readonly-modal" role="dialog" aria-modal="true" aria-labelledby="cc-detail-modal-title" variants={modalVariants} initial="initial" animate="enter" exit="exit" transition={transitionFor('subtle')}>
    <header><div><span className="cc-eyebrow">{plateHistory?'RASTREABILIDADE DA PLACA':'CONSULTA SOMENTE LEITURA'}</span><h2 id="cc-detail-modal-title">{detail.title}</h2>{data.plate_code&&<p className="cc-helper">Identificação física · {data.plate_code}</p>}</div><button className="cc-close" onClick={onClose} aria-label="Fechar">×</button></header>
    <div className="cc-readonly-content">
      {plateHistory?<>
        <div className="cc-summary-pills"><Badge tone="info">{data.movements?.length||0} movimentação(ões)</Badge><Badge tone={data.defects?.length?'warning':'good'}>{data.defects?.length||0} ocorrência(s) de dano</Badge><Badge tone="neutral">{data.versions?.length||0} evento(s) de versão</Badge></div>
        <section className="cc-history-section"><div className="cc-panel-head"><div><h2>Movimentações de custódia</h2><p>Retirada, retorno e alterações registradas ao longo do tempo.</p></div></div>
          {data.movements?.length?<div className="cc-timeline">{data.movements.map(event=><article key={event.id}><i/><div><strong>{event.event_type==='withdrawal'?'Retirada':event.event_type==='return'?'Retorno':event.event_type}</strong><p>{labelCustody(event.from)} → {labelCustody(event.to)} · OP {event.op_number||'—'}</p><small>{fmtDate(event.created_at)}</small>{event.note&&<small>{event.note}</small>}</div></article>)}</div>:<Empty title="Nenhuma movimentação registrada"/>}
        </section>
        <section className="cc-history-section"><div className="cc-panel-head"><div><h2>Ocorrências de dano</h2><p>Registro e situação das ocorrências associadas à placa.</p></div></div>
          {data.defects?.length?<div className="cc-history-cards">{data.defects.map(defect=><article key={defect.id}><div><Badge tone={defect.status==='resolved'?'good':'danger'}>{defect.status==='resolved'?'Resolvido':'Em aberto'}</Badge><small>{fmtDate(defect.created_at)}</small></div><strong>{defect.description}</strong>{defect.resolved_at&&<small>Resolvido em {fmtDate(defect.resolved_at)}</small>}{defect.resolution_note&&<p>{defect.resolution_note}</p>}</article>)}</div>:<Empty title="Nenhuma ocorrência de dano"/>}
        </section>
        <section className="cc-history-section"><div className="cc-panel-head"><div><h2>Versões e regravações</h2><p>Relação entre a identificação anterior e a nova versão.</p></div></div>
          {data.versions?.length?<div className="cc-history-cards">{data.versions.map((version,index)=><article key={`${version.old_code}-${version.new_code}-${index}`}><strong className="cc-mono">{version.old_code||'—'} → {version.new_code||'—'}</strong><p>{version.reason||'Regravação registrada'}</p>{version.notes&&<p>{version.notes}</p>}<small>{version.actor||'—'} · {fmtDate(version.created_at)}</small></article>)}</div>:<Empty title="Nenhuma regravação registrada"/>}
        </section>
      </>:<pre>{JSON.stringify(data,null,2)}</pre>}
    </div>
    <footer><Button onClick={onClose}>Fechar</Button></footer>
  </motion.div></motion.div>;
}
