export const THEMES = [
  {
    key: 'industrial-command',
    name: 'Industrial Dark',
    family: 'FIELD DESK / SIGNAL LIME',
    description: 'Oliva mineral, cal de alto contraste e sinalização de segurança.',
    primary: '#D7EF70',
    accent: '#F4A35F',
  },
  {
    key: 'liquid-glass',
    name: 'Liquid Glass',
    family: 'OPTICAL / PRISM GLASS',
    description: 'Vidro óptico com refração real de borda, dispersão cromática sutil e reflexos dinâmicos.',
    primary: '#C2B6FF',
    accent: '#84E5D2',
  },
  {
    key: 'precision-light',
    name: 'Clean Light',
    family: 'STUDIO / NATURAL PAPER',
    description: 'Papel mineral, tinta pinho e marcas terracota de revisão.',
    primary: '#294D45',
    accent: '#BB522E',
  },
  {
    key: 'blueprint-studio',
    name: 'Minimal Dark',
    family: 'MONOCHROME / QUIET OLIVE',
    description: 'Preto de estúdio, cinza mineral e verde-oliva contido.',
    primary: '#E5E3D5',
    accent: '#B7CA91',
  },
  {
    key: 'midnight-control',
    name: 'Midnight Blue',
    family: 'DEEP SEA / ION BLUE',
    description: 'Navegação azul profunda, íon ciano e marcadores periwinkle.',
    primary: '#69C5EF',
    accent: '#9BA8FF',
  },
  {
    key: 'graphite-executive',
    name: 'Graphite Pro',
    family: 'GRAPHITE / SOFT METAL',
    description: 'Metal fosco claro, carvão tipográfico e cobre refinado.',
    primary: '#2D3A40',
    accent: '#A36B36',
  },
] as const;

export type ThemeKey = (typeof THEMES)[number]['key'];

export const THEME_NAMES = Object.fromEntries(
  THEMES.map(theme => [theme.key, theme.name]),
) as Record<ThemeKey, string>;

const LEGACY_THEME_KEYS: Record<string, ThemeKey> = {
  'industrial-dark': 'industrial-command',
  'industrial-command': 'industrial-command',
  'liquid-glass': 'liquid-glass',
  'aurora-glass': 'liquid-glass',
  'clean-light': 'precision-light',
  'precision-light': 'precision-light',
  'porcelain-light': 'precision-light',
  'minimal-dark': 'blueprint-studio',
  'blueprint-studio': 'blueprint-studio',
  'obsidian-motion': 'blueprint-studio',
  'midnight-blue': 'midnight-control',
  'midnight-control': 'midnight-control',
  'graphite-pro': 'graphite-executive',
  'graphite-executive': 'graphite-executive',
};

export function resolveThemeKey(value: unknown): ThemeKey {
  return LEGACY_THEME_KEYS[String(value || '')] || 'industrial-command';
}
