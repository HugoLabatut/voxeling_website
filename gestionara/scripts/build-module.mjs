/**
-> Gestionara - build-module.mjs
-> Compiles one module's back office screens, apart from Gestionara
-> Copyright (c) Voxeling. All rights reserved.
**/

// pnpm build:module <name>
// modules/<name>/front/index.tsx -> modules/<name>/static/<name>/front/index.js and index.css

import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { build } from 'vite'

const name = process.argv[2]
if (!/^[a-z][a-z0-9_]{1,39}$/.test(name ?? '')) {
  console.error('Usage : pnpm build:module <nom du module>')
  process.exit(1)
}

const gestionara = fileURLToPath(new URL('..', import.meta.url))
const moduleDir = fileURLToPath(new URL(`../../modules/${name}/`, import.meta.url))
const entry = `${moduleDir}front/index.tsx`
if (!existsSync(entry)) {
  console.error(`${entry} est introuvable.`)
  process.exit(1)
}

// Provided by the running Gestionara (src/core/moduleRuntime.ts): a module must share its React and contexts.
// lucide-react is not listed: only the icons used are copied into the module.
const SHARED = {
  'react': 'GestionaraShared.react',
  'react/jsx-runtime': 'GestionaraShared.jsxRuntime',
  'react-router-dom': 'GestionaraShared.router',
  '@gestionara/sdk': 'GestionaraShared.sdk',
}

await build({
  configFile: false,
  root: gestionara,
  publicDir: false,
  plugins: [react()],
  define: { 'process.env.NODE_ENV': '"production"' },
  resolve: { dedupe: ['lucide-react'] },
  build: {
    outDir: `${moduleDir}static/${name}/front`,
    emptyOutDir: true,
    lib: {
      entry,
      formats: ['iife'],
      name: `GestionaraModules.${name}`,
      fileName: () => 'index.js',
      cssFileName: 'index',
    },
    rolldownOptions: {
      external: Object.keys(SHARED),
      output: { globals: SHARED, exports: 'default' },
    },
  },
})
