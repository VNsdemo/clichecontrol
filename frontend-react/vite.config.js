import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // Vite dev server uses /; FastAPI serves production assets under /react-assets/.
  base: command === 'serve' ? '/' : '/react-assets/',
  build: {
    outDir: '../app/static/react-comparativo',
    emptyOutDir: true,
    assetsDir: 'assets',
    // Keep both standard and WebKit backdrop-filter declarations. Lightning
    // CSS emitted only the alias here, which Chromium does not apply.
    cssMinify: 'esbuild',
    sourcemap: false
    // Vite 8 uses Rolldown. Keep its automatic code splitting instead of
    // the removed object form of output.manualChunks from Rollup.
  },
  server: {
    host: '127.0.0.1',
    port: 5174,
    strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:8000', '/static': 'http://127.0.0.1:8000' }
  }
}));
