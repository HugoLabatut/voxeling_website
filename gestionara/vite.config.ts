/**
-> Gestionara - vite.config.ts
-> Vite build configuration
-> Copyright (c) Voxeling. All rights reserved.
**/

import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  base: '/static/',
  plugins: [react()],
  resolve: {
    alias: { '@gestionara/sdk': fileURLToPath(new URL('./src/sdk.ts', import.meta.url)) },
    dedupe: ['react', 'react-dom', 'react-router-dom', 'lucide-react'],
  },
  server: { fs: { allow: ['..'] } },
  build: {
    // Read by django-vite in production (dist/.vite/manifest.json)
    manifest: true,
    outDir: 'dist',
    emptyOutDir: true,
    rolldownOptions: {
      // Same entry point as {% vite_asset 'src/main.tsx' %}
      input: 'src/main.tsx',
    },
  },
})
