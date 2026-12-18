import { describe, expect, it } from 'vitest';
import { hashForRoute, readRouteFromHash } from './router.ts';

describe('rota direta da experiência React', () => {
  it('restaura uma seção e a consulta do código do item', () => {
    expect(readRouteFromHash('#/consult?q=37.546.5')).toEqual({ view: 'consult', query: '37.546.5' });
  });

  it('ignora consulta em seções que não fazem pesquisa operacional', () => {
    expect(readRouteFromHash('#/folders?q=ignorar')).toEqual({ view: 'folders', query: '' });
  });

  it('normaliza rota desconhecida e codifica a busca', () => {
    expect(readRouteFromHash('#/rota-inexistente')).toEqual({ view: 'dashboard', query: '' });
    expect(hashForRoute('consult', '  37.546.5  ')).toBe('#/consult?q=37.546.5');
    expect(hashForRoute('admin', 'não aplicar')).toBe('#/admin');
  });
});
