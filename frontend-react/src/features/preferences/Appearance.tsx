import React, { useMemo } from 'react';
import { flushSync } from 'react-dom';
import { LayoutGroup, motion } from 'motion/react';
import { DEFAULT_PREFS } from '../../shared/index.ts';
import { THEMES, resolveThemeKey } from '../../shared/themes.ts';
import { Button, PageTitle, Panel } from '../../components/ui/index.tsx';
import { useMotionExperience } from '../../motion/context.tsx';
import { springFor } from '../../motion/system.ts';

const PREFERENCE_KEYS = [
  'theme', 'animation_intensity', 'glass_effects', 'accent_color', 'primary_color',
  'density', 'visual_intensity', 'gradients', 'motion_flair', 'background_effects',
] as const;

function preferenceSnapshot(value) {
  return Object.fromEntries(PREFERENCE_KEYS.map(key => [key, value?.[key] ?? DEFAULT_PREFS[key]]));
}

export default function Appearance({ apiCall, toast, prefs, setPrefs, saved, setSaved, glassStyle, setGlassStyle }) {
  const motionProfile = useMotionExperience();
  const currentTheme = THEMES.find(theme => theme.key === resolveThemeKey(prefs.theme)) || THEMES[0];
  const hasChanges = useMemo(
    () => JSON.stringify(preferenceSnapshot(prefs)) !== JSON.stringify(preferenceSnapshot(saved)),
    [prefs, saved],
  );
  const update = (key, value) => {
    const commit = () => setPrefs(current => ({
      ...current,
      [key]: value,
      ...(key === 'theme' && resolveThemeKey(value) === 'liquid-glass' ? { glass_effects: true } : {}),
    }));
    if (key === 'theme' && motionProfile.enabled && !motionProfile.reduced) {
      const viewDocument = document as Document & {
        startViewTransition?: (callback: () => void) => { finished?: Promise<void> };
      };
      if (typeof viewDocument.startViewTransition === 'function') {
        try {
          const transition = viewDocument.startViewTransition(() => flushSync(commit));
          transition.finished?.catch(() => undefined);
          return;
        } catch {
          // Browsers that expose but cannot complete View Transitions use the Motion fallback.
        }
      }
    }
    commit();
  };

  async function save() {
    try {
      const result = await apiCall('/api/me/preferences', {
        method: 'PUT',
        body: preferenceSnapshot(prefs),
      });
      setPrefs(result);
      setSaved({ ...result });
      toast('Aparência salva nesta conta.');
    } catch (error) {
      toast(error instanceof Error ? error.message : 'Não foi possível salvar as preferências.', 'error');
    }
  }

  function cancel() {
    setPrefs({ ...saved });
    toast('Alterações descartadas.');
  }

  function reset() {
    setPrefs({ ...DEFAULT_PREFS });
    toast('Padrões visuais preparados. Salve para aplicar à conta.');
  }

  return <>
    <PageTitle view="appearance" actions={hasChanges
      ? <span className="cc-theme-unsaved" role="status">ALTERAÇÕES NÃO SALVAS</span>
      : <span className="cc-theme-saved" role="status">PREFERÊNCIAS SALVAS</span>}
    />

    <Panel
      title="Linguagem Liquid Glass"
      sub="Alterne entre duas interpretações do mesmo material. A escolha é aplicada imediatamente e fica salva neste navegador, sem alterar dados ou preferências operacionais da conta."
    >
      <div className="cc-glass-style-switch" role="group" aria-label="Estilo Liquid Glass">
        <button type="button" className={`cc-glass-style-option cc-glass-style-option--ios${glassStyle === 'ios26' ? ' is-active' : ''}`} aria-pressed={glassStyle === 'ios26'} onClick={() => setGlassStyle('ios26')}>
          <span className="cc-glass-style-art cc-glass-style-art--ios" aria-hidden="true"><i /><i /><i /></span>
          <span className="cc-glass-style-copy"><strong>iOS 26</strong><small>Óptico · cromático · expressivo</small></span>
          <span className="cc-glass-style-check" aria-hidden="true">{glassStyle === 'ios26' ? '✓' : ''}</span>
        </button>
        <button type="button" className={`cc-glass-style-option cc-glass-style-option--tahoe${glassStyle === 'tahoe' ? ' is-active' : ''}`} aria-pressed={glassStyle === 'tahoe'} onClick={() => setGlassStyle('tahoe')}>
          <span className="cc-glass-style-art cc-glass-style-art--tahoe" aria-hidden="true"><i /><i /><i /></span>
          <span className="cc-glass-style-copy"><strong>macOS Tahoe</strong><small>Refinado · profundo · discreto</small></span>
          <span className="cc-glass-style-check" aria-hidden="true">{glassStyle === 'tahoe' ? '✓' : ''}</span>
        </button>
      </div>
    </Panel>

    <Panel
      title="Galeria de temas"
      sub="Cada prévia representa o mesmo conjunto de componentes com superfícies, contraste e sinais próprios. A escolha é aplicada agora e só persiste nesta conta ao salvar."
    >
      <LayoutGroup id="cc-theme-gallery"><motion.div className="cc-theme-grid" role="group" aria-label="Selecionar tema da interface" variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.045, delayChildren: 0.025 } } }} initial={motionProfile.enabled ? 'hidden' : false} animate={motionProfile.enabled ? 'visible' : undefined}>
        {THEMES.map(theme => {
          const selected = resolveThemeKey(prefs.theme) === theme.key;
          return <motion.button
            key={theme.key}
            type="button"
            className="cc-theme-card"
            variants={{ hidden: { opacity: 0, y: 10 }, visible: { opacity: 1, y: 0, transition: springFor(motionProfile.reduced, motionProfile.visualIntensity === 'vivid') } }}
            whileHover={motionProfile.enabled ? { y: motionProfile.flair ? -4 : -2, scale: motionProfile.flair ? 1.012 : 1.006, transition: springFor(motionProfile.reduced, motionProfile.visualIntensity === 'vivid') } : undefined}
            whileTap={motionProfile.enabled ? { scale: 0.986 } : undefined}
            data-theme-scope={theme.key}
            aria-pressed={selected}
            aria-label={`${theme.name}${selected ? ', selecionado' : ''}`}
            onClick={() => update('theme', theme.key)}
          >
            {selected && <motion.span className="cc-theme-selected-outline" layoutId="cc-theme-selected-outline" transition={springFor(motionProfile.reduced, motionProfile.visualIntensity === 'vivid')} aria-hidden="true" />}
            <span className="cc-theme-preview-frame" aria-hidden="true">
              <span className="cc-theme-preview-chrome">
                <i className="cc-theme-preview-logo">C</i>
                <small>CLICHÊ CONTROL</small>
                <span className="cc-theme-preview-live"><i /> AO VIVO</span>
              </span>
              <span className="cc-theme-preview-view">
                <span className="cc-theme-preview-rail"><i /><i /><i /><i /><i /></span>
                <span className="cc-theme-preview-main">
                  <span className="cc-theme-preview-kicker">CC / ESTOQUE · PAINEL 01</span>
                  <strong className="cc-theme-preview-heading">Controle de produção<span>.</span></strong>
                  <span className="cc-theme-preview-query"><i /> CÓDIGO, COBOL, GAR OU PASTA</span>
                  <span className="cc-theme-preview-metrics"><i><b>ITENS</b><strong>—</strong></i><i><b>DISPONÍVEIS</b><strong>—</strong></i><i><b>PLACAS</b><strong>—</strong></i><i><b>PASTAS</b><strong>—</strong></i></span>
                  <span className="cc-theme-preview-board">
                    <span className="cc-theme-preview-bars"><i /><i /><i /><i /></span>
                    <span className="cc-theme-preview-table"><i /><i /><i /></span>
                  </span>
                </span>
              </span>
            </span>
            <span className="cc-theme-card-footer">
              <span><strong>{theme.name}</strong><small>{theme.family}</small></span>
              <span className="cc-theme-card-check" aria-hidden="true">{selected ? '✓' : ''}</span>
            </span>
            <span className="cc-theme-card-description">{theme.description}</span>
          </motion.button>;
        })}
      </motion.div></LayoutGroup>
      <div className="cc-theme-gallery-note"><i aria-hidden="true">◈</i><span>Pré-visualização interativa: clique em um tema para atualizar a interface inteira; suas preferências salvas continuam intactas até confirmar.</span></div>
    </Panel>

    <div className="cc-theme-controls">
      <Panel title="Cores pessoais" sub={`Cores funcionais de ${currentTheme.name}. O seletor mantém os limites de cor validados pela API.`}>
        <div className="cc-color-grid">
          <label>Cor primária
            <span className="cc-color-control"><input aria-label="Cor primária" type="color" value={prefs.primary_color === DEFAULT_PREFS.primary_color ? currentTheme.primary : prefs.primary_color} onChange={event => update('primary_color', event.target.value)} /><code>{prefs.primary_color === DEFAULT_PREFS.primary_color ? currentTheme.primary : prefs.primary_color}</code></span>
          </label>
          <label>Cor de destaque
            <span className="cc-color-control"><input aria-label="Cor de destaque" type="color" value={prefs.accent_color === DEFAULT_PREFS.accent_color ? currentTheme.accent : prefs.accent_color} onChange={event => update('accent_color', event.target.value)} /><code>{prefs.accent_color === DEFAULT_PREFS.accent_color ? currentTheme.accent : prefs.accent_color}</code></span>
          </label>
        </div>
      </Panel>

      <Panel title="Ritmo e ambiente" sub="Movimento breve e funcional. A preferência do sistema por movimento reduzido sempre prevalece.">
        <div className="cc-form-stack">
          <label className="cc-field"><span>Intensidade das animações</span><select value={prefs.animation_intensity || 'subtle'} onChange={event => update('animation_intensity', event.target.value)}><option value="off">Desligadas</option><option value="subtle">Discretas</option><option value="normal">Normais</option></select></label>
          <label className="cc-field"><span>Densidade</span><select value={prefs.density || 'normal'} onChange={event => update('density', event.target.value)}><option value="compact">Compacta</option><option value="normal">Normal</option><option value="relaxed">Ampla</option></select></label>
          <label className="cc-field"><span>Intensidade visual</span><select value={prefs.visual_intensity || 'standard'} onChange={event => update('visual_intensity', event.target.value)}><option value="muted">Discreta</option><option value="standard">Padrão</option><option value="vivid">Viva</option></select></label>
          {[
            ['glass_effects', 'Vidro óptico e refração'],
            ['gradients', 'Gradientes e profundidade'],
            ['motion_flair', 'Ênfase de interação'],
            ['background_effects', 'Luz ambiental'],
          ].map(([key, label]) => <label className="cc-toggle" key={key}><span>{label}</span><input type="checkbox" checked={!!prefs[key]} onChange={event => update(key, event.target.checked)} /></label>)}
        </div>
      </Panel>
    </div>

    <div className="cc-appearance-actions" aria-label="Ações das preferências visuais">
      <span>{hasChanges ? 'Prévia local · ainda não salva' : `Em uso · ${currentTheme.name}`}</span>
      <Button onClick={reset}>Restaurar padrões</Button>
      <Button onClick={cancel} disabled={!hasChanges}>Cancelar</Button>
      <Button variant="primary" onClick={save} disabled={!hasChanges}>Salvar preferências</Button>
    </div>
  </>;
}
