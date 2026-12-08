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
    // Lu par django-vite en production (dist/.vite/manifest.json)
    manifest: true,
    outDir: 'dist',
    emptyOutDir: true,
    rolldownOptions: {
      // Même point d'entrée que {% vite_asset 'src/main.tsx' %}
      input: 'src/main.tsx',
    },
  },
})
