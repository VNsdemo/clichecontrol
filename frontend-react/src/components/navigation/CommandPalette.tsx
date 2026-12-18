import React, { useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { modalVariants, transitionFor } from '../../motion/system.ts';

export default function CommandPalette({ open, groups, onClose, onNavigate, onSearch }) {
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const inputRef = useRef(null);
  const activeOptionRef = useRef(null);
  const previousFocus = useRef(null);

  const commands = useMemo(() => groups.flatMap(group => group.items.map(item => {
    const entry = Array.isArray(item) ? { id: item[0], label: item[1], icon: item[2] } : item;
    return { ...entry, group: group.group };
  })), [groups]);
  const filtered = useMemo(() => {
    const normalized = query.trim().toLocaleLowerCase('pt-BR');
    const matched = !normalized ? commands : commands.filter(command =>
      `${command.label} ${command.group} ${command.id}`.toLocaleLowerCase('pt-BR').includes(normalized),
    );
    return query.trim()
      ? [{ id: '__search__', label: `Pesquisar “${query.trim()}”`, group: 'BUSCA OPERACIONAL', icon: '⌕' }, ...matched]
      : matched;
  }, [commands, query]);

  useEffect(() => {
    if (!open) return undefined;
    previousFocus.current = document.activeElement;
    setQuery('');
    setActive(0);
    const frame = requestAnimationFrame(() => inputRef.current?.focus());
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      cancelAnimationFrame(frame);
      document.body.style.overflow = previousOverflow;
      previousFocus.current?.focus?.();
    };
  }, [open]);

  useEffect(() => {
    setActive(current => Math.min(current, Math.max(0, filtered.length - 1)));
  }, [filtered.length]);

  useEffect(() => {
    activeOptionRef.current?.scrollIntoView?.({ block: 'nearest' });
  }, [active, filtered.length]);

  function choose(command) {
    if (!command) return;
    onClose();
    if (command.id === '__search__') onSearch(query.trim());
    else onNavigate(command.id);
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="cc-command-backdrop"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={transitionFor('subtle')}
          onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}
        >
          <motion.section
            className="cc-command-palette"
            role="dialog" aria-modal="true" aria-labelledby="cc-command-title"
            variants={modalVariants}
            initial="initial" animate="enter" exit="exit"
            transition={transitionFor('normal')}
            onKeyDown={event => {
              if (event.key === 'Escape') { event.preventDefault(); onClose(); }
              if (event.key === 'ArrowDown') { event.preventDefault(); setActive(value => Math.min(value + 1, filtered.length - 1)); }
              if (event.key === 'ArrowUp') { event.preventDefault(); setActive(value => Math.max(value - 1, 0)); }
              if (event.key === 'Enter') { event.preventDefault(); choose(filtered[active]); }
              if (event.key === 'Tab') {
                const focusable = event.currentTarget.querySelectorAll<HTMLElement>('input,button:not(:disabled)');
                if (!focusable.length) return;
                const first = focusable[0], last = focusable[focusable.length - 1];
                if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
                else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
              }
            }}
          >
            <header><span className="cc-command-mark">⌘</span><h2 id="cc-command-title">Ir para…</h2><kbd>ESC</kbd></header>
            <label className="cc-command-input-wrap">
              <span aria-hidden="true">⌕</span>
              <input ref={inputRef} value={query} onChange={event => { setQuery(event.target.value); setActive(0); }} placeholder="Buscar tela ou digitar código de item…" aria-label="Buscar comandos ou código de item" />
            </label>
            <div className="cc-command-results" role="listbox" aria-label="Resultados de navegação">
              {filtered.length ? filtered.map((command, index) => (
                <React.Fragment key={`cmd-${command.id}`}>
                {(index === 0 || filtered[index - 1].group !== command.group) && <span className="cc-command-group-label">{command.group}</span>}
                <motion.button layout="position" initial={{opacity:0,y:4}} animate={{opacity:1,y:0}} transition={transitionFor('subtle')}
                  ref={active === index ? activeOptionRef : null}
                  type="button" role="option" aria-selected={active === index}
                  className={`${active === index ? 'active' : ''}${command.id === '__search__' ? ' cc-command-search-result' : ''}`} key={command.id}
                  onMouseEnter={() => setActive(index)} onClick={() => choose(command)}
                >{active === index && <motion.span aria-hidden="true" className="cc-command-active" layoutId="cc-command-active" transition={transitionFor('subtle')} />}
                  <span className="cc-command-icon">{command.icon}</span>
                  <span className="cc-command-copy"><b>{command.label}</b><small>{command.group}</small></span>
                  {active === index && <kbd>ENTER</kbd>}
                </motion.button></React.Fragment>
              )) : <p className="cc-command-empty">Nenhuma tela encontrada.</p>}
            </div>
            <footer><span><kbd>↑</kbd><kbd>↓</kbd> navegar</span><span><kbd>↵</kbd> abrir</span><span><kbd>ESC</kbd> fechar</span></footer>
          </motion.section>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
