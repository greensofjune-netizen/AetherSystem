import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import AetherAppPlain from './AetherAppLive.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AetherAppPlain />
  </StrictMode>,
)
