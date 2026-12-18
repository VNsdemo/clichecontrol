import { motion } from 'motion/react';

type Size = 'sm' | 'md' | 'lg';

export function SplitFlap({
  value,
  digits = 4,
  size = 'md',
}: {
  value: number;
  digits?: number;
  size?: Size;
}) {
  const str = String(value).padStart(digits, '0').slice(-digits);
  return (
    <span className={`splitflap splitflap-${size}`}>
      {str.split('').map((d, i) => (
        <span key={i} className="splitflap-digit">
          <motion.span
            className="splitflap-strip"
            animate={{ y: `-${Number(d) * 10}%` }}
            transition={{ type: 'spring', stiffness: 180, damping: 22, mass: 0.5 }}
          >
            {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
              <span key={n}>{n}</span>
            ))}
          </motion.span>
        </span>
      ))}
    </span>
  );
}