import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App'
import { BetSlipProvider } from './context/BetSlipContext'
import { WalletProvider } from './context/WalletContext'
import { ThemeProvider } from './context/ThemeContext'
import { NotificationProvider } from './context/NotificationContext'
import { SweatStationProvider } from './context/SweatStationContext'
import { UserProvider } from './context/UserContext'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <UserProvider>
        <BetSlipProvider>
          <WalletProvider>
            <NotificationProvider>
              <SweatStationProvider>
                <App />
              </SweatStationProvider>
            </NotificationProvider>
          </WalletProvider>
        </BetSlipProvider>
      </UserProvider>
    </ThemeProvider>
  </StrictMode>
)
