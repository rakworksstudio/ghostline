import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Hash-routed static build. `base: './'` keeps the bundle portable across
// GitHub Pages sub-paths, Vercel and Cloudflare Pages without rewrites.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    target: 'es2020',
    sourcemap: false,
    chunkSizeWarningLimit: 900,
  },
});
