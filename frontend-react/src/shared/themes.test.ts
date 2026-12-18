import { describe, expect, it } from 'vitest';
import { resolveThemeKey, THEMES } from './themes.ts';

describe('sistema de temas da interface', () => {
  it('expõe seis identidades visuais distintas e canônicas', () => {
    expect(THEMES.map(theme => theme.name)).toEqual([
      'Industrial Dark', 'Liquid Glass', 'Clean Light', 'Minimal Dark', 'Midnight Blue', 'Graphite Pro',
    ]);
    for (const theme of THEMES) {
      expect(theme.primary).toMatch(/^#[0-9a-f]{6}$/i);
      expect(theme.accent).toMatch(/^#[0-9a-f]{6}$/i);
      expect(theme.description.length).toBeGreaterThan(20);
    }
  });

  it('migra nomes já salvos sem alterar preferências no servidor', () => {
    expect(resolveThemeKey('industrial-dark')).toBe('industrial-command');
    expect(resolveThemeKey('clean-light')).toBe('precision-light');
    expect(resolveThemeKey('minimal-dark')).toBe('blueprint-studio');
    expect(resolveThemeKey('midnight-blue')).toBe('midnight-control');
    expect(resolveThemeKey('graphite-pro')).toBe('graphite-executive');
    expect(resolveThemeKey('valor-desconhecido')).toBe('industrial-command');
  });
});
