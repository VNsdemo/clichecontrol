import type { Transition, Variants } from 'motion/react';

export type MotionIntensity = 'off' | 'subtle' | 'normal' | 'vivid' | string;

const EASE_OUT = [0.16, 1, 0.3, 1] as const;
const EASE_STANDARD = [0.22, 0.68, 0.08, 1] as const;
const EASE_SOFT = [0.2, 0.72, 0.18, 1] as const;

export const MOTION = {
  duration: {
    instant: 0.1,
    standard: 0.2,
    deliberate: 0.32,
    spatial: 0.42,
  },
  distance: {
    micro: 2,
    control: 7,
    panel: 28,
    page: 13,
  },
  ease: {
    enter: EASE_OUT,
    standard: EASE_STANDARD,
    soft: EASE_SOFT,
  },
  spring: {
    type: 'spring',
    stiffness: 470,
    damping: 36,
    mass: 0.72,
  },
  spatialSpring: {
    type: 'spring',
    stiffness: 340,
    damping: 31,
    mass: 0.82,
  },
} as const;

/** Route motion stays inside the scroll viewport; it never transforms the fixed app shell/sidebar. */
export const routeVariants: Variants = {
  initial: { opacity: 0, x: MOTION.distance.page, y: 4, scale: 0.997 },
  enter: { opacity: 1, x: 0, y: 0, scale: 1 },
  exit: { opacity: 0, x: -MOTION.distance.control, y: -1, scale: 0.999 },
};

export const pageHeadingVariants: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.052, delayChildren: 0.035 } },
};

export const headingItemVariants: Variants = {
  hidden: { opacity: 0, y: 9 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.24, ease: EASE_OUT } },
};

export const surfaceVariants: Variants = {
  hidden: { opacity: 0, y: 11, scale: 0.994 },
  visible: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.3, ease: EASE_OUT } },
};

export const metricVariants: Variants = {
  hidden: { opacity: 0, y: 12, scale: 0.985 },
  visible: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.34, ease: EASE_OUT } },
};

export const modalVariants: Variants = {
  initial: { opacity: 0, y: 18, scale: 0.972 },
  enter: { opacity: 1, y: 0, scale: 1 },
  exit: { opacity: 0, y: 9, scale: 0.988 },
};

export const drawerVariants: Variants = {
  initial: { opacity: 0, x: MOTION.distance.panel, scale: 0.992 },
  enter: { opacity: 1, x: 0, scale: 1 },
  exit: { opacity: 0, x: MOTION.distance.panel * 0.7, scale: 0.996 },
};

export const listItemVariants: Variants = {
  hidden: { opacity: 0, y: 5, x: -2 },
  visible: { opacity: 1, y: 0, x: 0 },
};

export const listVariants: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.036, delayChildren: 0.035 } },
};

export const dashboardVariants: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.072, delayChildren: 0.045 } },
};

export const dashboardSectionVariants: Variants = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.34, ease: EASE_OUT } },
};

export const commandRowVariants: Variants = {
  hidden: { opacity: 0, x: -5 },
  visible: { opacity: 1, x: 0, transition: { duration: 0.2, ease: EASE_OUT } },
};

export function transitionFor(
  intensity: MotionIntensity,
  reduced = false,
  delay = 0,
): Transition {
  if (reduced || intensity === 'off') return { duration: 0.001 };
  if (intensity === 'vivid') {
    return { ...MOTION.spatialSpring, delay } as Transition;
  }
  if (intensity === 'normal') {
    return { type: 'tween', duration: MOTION.duration.standard, ease: MOTION.ease.standard, delay };
  }
  return { type: 'tween', duration: MOTION.duration.instant, ease: MOTION.ease.enter, delay };
}

export function springFor(reduced = false, vivid = false, delay = 0): Transition {
  if (reduced) return { duration: 0.001 };
  return { ...(vivid ? MOTION.spatialSpring : MOTION.spring), delay } as Transition;
}

export function overlayTransition(intensity: MotionIntensity, reduced = false): Transition {
  if (reduced || intensity === 'off') return { duration: 0.001 };
  return { type: 'tween', duration: intensity === 'subtle' ? 0.14 : 0.22, ease: EASE_SOFT };
}
