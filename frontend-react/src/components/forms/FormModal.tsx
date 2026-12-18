import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'motion/react';
import { Button } from '../ui/index.tsx';
import { modalVariants, transitionFor } from '../../motion/system.ts';
export default function FormModal({config,onClose,onToast}) {
  const [values,setValues]=useState(()=>({...config.initial}));
  const [busy,setBusy]=useState(false);
  const [formError,setFormError]=useState('');
  const busyRef=useRef(false);
  busyRef.current=busy;
  const dialogRef=useRef(null);
  const previousFocus=useRef(null);
  const set=(key,value)=>{setValues(v=>({...v,[key]:value}));setFormError('');};
  useEffect(()=>{
    previousFocus.current=document.activeElement;
    const previousOverflow=document.body.style.overflow;
    document.body.style.overflow='hidden';
    const focusFirst=()=>dialogRef.current?.querySelector('input:not([type=checkbox]),textarea,select,button')?.focus();
    const frame=requestAnimationFrame(focusFirst);
    const handleKeys=event=>{
      if(event.key==='Escape'&&!busyRef.current){event.preventDefault();onClose();return;}
      if(event.key==='Tab'){
        const nodes=dialogRef.current?.querySelectorAll('button:not(:disabled),input:not(:disabled),select:not(:disabled),textarea:not(:disabled),[tabindex]:not([tabindex="-1"])');
        if(!nodes?.length)return;
        const first=nodes[0],last=nodes[nodes.length-1];
        if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
        else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
      }
    };
    window.addEventListener('keydown',handleKeys);
    return()=>{cancelAnimationFrame(frame);window.removeEventListener('keydown',handleKeys);document.body.style.overflow=previousOverflow;previousFocus.current?.focus?.();};
  },[onClose]);
  async function submit(e){e.preventDefault();setBusy(true);setFormError('');try{await config.onSubmit(values);onClose();}catch(err){setFormError(err.message||'Não foi possível concluir a operação.');onToast(err.message,'error');}finally{setBusy(false);}}
  return <motion.div className="cc-modal-backdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} transition={transitionFor('subtle')} onMouseDown={e=>{if(e.target===e.currentTarget&&!busy)onClose();}}><motion.div ref={dialogRef} className="cc-modal" role="dialog" aria-modal="true" aria-labelledby="cc-modal-title" variants={modalVariants} initial="initial" animate="enter" exit="exit" transition={transitionFor('subtle')}><header><div><span className="cc-eyebrow">AÇÃO CONTROLADA</span><h2 id="cc-modal-title">{config.title}</h2></div><button className="cc-close" type="button" onClick={onClose} disabled={busy} aria-label="Fechar">×</button></header>{config.note&&<div className="cc-modal-note">{config.note}</div>}{formError&&<div className="cc-banner danger cc-form-error" role="alert">{formError}</div>}<form onSubmit={submit}><div className="cc-form-grid">{config.fields.map(field=><label key={field.name} className={`cc-field ${field.full?'full':''} ${field.type==='checkbox'?'check':''}`}><span>{field.label}</span>{field.type==='textarea'?<textarea required={field.required} minLength={field.minLength} maxLength={field.maxLength} rows={field.rows||3} placeholder={field.placeholder} value={values[field.name]??''} onChange={e=>set(field.name,e.target.value)}/>:field.type==='select'?<select required={field.required} value={values[field.name]??''} onChange={e=>set(field.name,e.target.value)}>{(field.options||[]).map(option=><option key={String(option.value)} value={option.value}>{option.label}</option>)}</select>:field.type==='checkbox'?<input type="checkbox" checked={!!values[field.name]} onChange={e=>set(field.name,e.target.checked)}/>:<input type={field.type||'text'} required={field.required} minLength={field.minLength} maxLength={field.maxLength} min={field.min} max={field.max} step={field.step} placeholder={field.placeholder} value={values[field.name]??''} onChange={e=>set(field.name,e.target.value)}/ >}{field.hint&&<small>{field.hint}</small>}</label>)}</div><footer><Button onClick={onClose} disabled={busy}>Cancelar</Button><Button type="submit" variant="primary" disabled={busy}>{busy?'Processando…':config.submitLabel||'Confirmar'}</Button></footer></form></motion.div></motion.div>;
}
