import { describe, expect, it } from 'vitest';
import {
  MOTION,
  dashboardVariants,
  listVariants,
  routeVariants,
  springFor,
  transitionFor,
} from './system.ts';

describe('sistema de motion contextual', () => {
  it('mantém o movimento da rota dentro do conteúdo, sem transformar a casca do app', () => {
    expect(routeVariants.initial).toMatchObject({ opacity: 0, x: MOTION.distance.page });
    expect(routeVariants.enter).toMatchObject({ opacity: 1, x: 0, y: 0 });
  });

  it('aplica movimento mínimo quando a preferência ou o sistema pedem redução', () => {
    expect(transitionFor('off')).toMatchObject({ duration: 0.001 });
    expect(transitionFor('normal', true)).toMatchObject({ duration: 0.001 });
    expect(springFor(true)).toMatchObject({ duration: 0.001 });
  });

  it('diferencia o ritmo padrão do movimento vívido', () => {
    expect(transitionFor('subtle').duration).toBeLessThan(transitionFor('normal').duration);
    expect(transitionFor('vivid').type).toBe('spring');
    expect(springFor(false, true)).toMatchObject({ stiffness: MOTION.spatialSpring.stiffness });
  });

  it('coordena a entrada das métricas e listas com escalonamento temporal', () => {
    expect(dashboardVariants.visible).toHaveProperty('transition.staggerChildren');
    expect(listVariants.visible).toHaveProperty('transition.staggerChildren');
  });
});
