import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App'
import { BetSlipProvider } from './context/BetSlipContext'
import { WalletProvider } from './context/WalletContext'
import { ThemeProvider } from './context/ThemeContext'
import { NotificationProvider } from './context/NotificationContext'
import { SweatStationProvider } from './context/SweatStationContext'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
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
  </StrictMode>
)
