/**
-> Gestionara - main.tsx
-> Back office entry point
-> Copyright (c) Voxeling. All rights reserved.
**/

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
