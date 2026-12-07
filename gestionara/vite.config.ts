import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  base: '/static/',
  plugins: [react()],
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
