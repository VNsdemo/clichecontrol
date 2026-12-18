import { defineConfig, mergeConfig } from 'vitest/config';
import viteConfig from './vite.config.js';

const baseConfig = viteConfig({ command: 'serve', mode: 'test' });

export default mergeConfig(baseConfig, defineConfig({
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    clearMocks: true,
    restoreMocks: true,
    testTimeout: 10000,
  },
}));
