import React from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { transitionFor } from '../../motion/system.ts';
export default function Toast({state,onClose}){return <AnimatePresence>{state&&<motion.div className={`cc-toast ${state.type}`} role={state.type==='error'?'alert':'status'} aria-live={state.type==='error'?'assertive':'polite'} aria-atomic="true" initial={{opacity:0,x:14}} animate={{opacity:1,x:0}} exit={{opacity:0,x:8}} transition={transitionFor('subtle')}><i aria-hidden="true">{state.type==='error'?'!':'✓'}</i><span>{state.message}</span><button type="button" onClick={onClose} aria-label="Fechar notificação">×</button></motion.div>}</AnimatePresence>;}
