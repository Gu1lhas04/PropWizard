import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App'
import { BetSlipProvider } from './context/BetSlipContext'
import { WalletProvider } from './context/WalletContext'
import { ThemeProvider } from './context/ThemeContext'
import { NotificationProvider } from './context/NotificationContext'
import { SweatStationProvider } from './context/SweatStationContext'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from './api/queryClient'
import { setupPwa } from './lib/pwa'

setupPwa()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
    <ThemeProvider>
        <BetSlipProvider>
          <WalletProvider>
            <NotificationProvider>
              <SweatStationProvider>
                <App />
              </SweatStationProvider>
            </NotificationProvider>
          </WalletProvider>
        </BetSlipProvider>
    </ThemeProvider>
    </QueryClientProvider>
  </StrictMode>
)
