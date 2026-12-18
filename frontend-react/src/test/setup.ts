import '@testing-library/jest-dom/vitest';
import { afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';

afterEach(() => {
  cleanup();
  document.body.style.overflow = '';
  document.documentElement.removeAttribute('data-theme');
  document.documentElement.removeAttribute('data-anim');
  document.documentElement.removeAttribute('data-density');
  document.documentElement.className = '';
});
