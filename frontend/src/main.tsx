import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'   // importa Tailwind
import App from './App'  // sem a extensão

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
)
