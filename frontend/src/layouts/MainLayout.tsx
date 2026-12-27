import React from "react";
import Sidebar from "@/pages/Sidebar";
import SearchBarWithResults from "@/pages/SearchBarWithResults";
import BottomNav from "@/components/BottomNav";
import BetSlip from "@/components/BetSlip";
import NotificationPanel from "@/components/NotificationPanel";
import { useBetSlip } from "@/context/BetSlipContext";
import { useWallet } from "@/context/WalletContext";
import { useTheme } from "@/context/ThemeContext";

import { FiHome, FiUser, FiStar, FiCalendar, FiTrendingUp, FiZap, FiBarChart2 } from "react-icons/fi";
import { FiFileText, FiActivity } from "react-icons/fi";
import { FiSun, FiMoon, FiBell, FiAward } from "react-icons/fi";
import { useNavigate } from "react-router-dom";
import { useSweatStation } from "@/context/SweatStationContext";
import SweatStationPanel from "@/components/SweatStationPanel";
import InstallPrompt from "@/components/InstallPrompt";
import MobileAppPromo from "@/components/MobileAppPromo";


interface MenuItem {
  icon: React.ReactNode;
  label: string;
  path: string;
}

const menuItems: MenuItem[] = [
  { icon: <FiHome />, label: "Home", path: "/dashboard" },
  { icon: <FiUser />, label: "Jogadores", path: "/players" },
  { icon: <FiStar />, label: "Equipas", path: "/teams" },
  { icon: <FiCalendar />, label: "Jogos", path: "/games" },
  { icon: <FiTrendingUp />, label: "Props", path: "/props-analysis" },
  { icon: <FiBarChart2 />, label: "Rankings", path: "/rankings" },
  { icon: <FiFileText />, label: "Historico", path: "/bet-history" },
  { icon: <FiZap />, label: "Premium", path: "/premium" },
];

interface MainLayoutProps {
  children: React.ReactNode;
}

const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  const { items, toggleSlip, totalOdds } = useBetSlip();
  const { balance } = useWallet();
  const { theme, toggleTheme } = useTheme();
  const { activeBets, toggleSweat } = useSweatStation();
  const navigate = useNavigate();

  return (
    <div
      className="flex h-screen w-screen overflow-hidden transition-colors duration-300"
      style={{ backgroundColor: "var(--pw-bg)", color: "var(--pw-text)" }}
    >

      {/* SIDEBAR — Desktop */}
      <div className="hidden md:flex flex-col w-20 z-50">
        <Sidebar menuItems={menuItems} />
      </div>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col overflow-hidden relative">

        {/* Header */}
        <header
          className="p-4 z-10 flex justify-between items-center transition-colors duration-300"
          style={{
            backgroundColor: "var(--pw-surface)",
            borderBottom: "1px solid var(--pw-border)",
            boxShadow: "var(--pw-glow)",
          }}
        >
          <div className="flex-1 min-w-0">
            <SearchBarWithResults />
          </div>

          {/* Ligas e classificação */}
          <button
            onClick={() => navigate("/ligas")}
            className="ml-3 p-2 rounded-lg transition-colors duration-200 cursor-pointer hidden md:inline-flex"
            style={{ backgroundColor: "var(--pw-accent-soft)", color: "var(--pw-accent)" }}
            title="Ligas"
            aria-label="Ligas"
          >
            <FiAward className="w-5 h-5" />
          </button>

          {/* Alertas (Telegram) */}
          <button
            onClick={() => navigate("/alertas")}
            className="ml-3 p-2 rounded-lg transition-colors duration-200 cursor-pointer hidden md:inline-flex"
            style={{ backgroundColor: "var(--pw-accent-soft)", color: "var(--pw-accent)" }}
            title="Alertas"
            aria-label="Alertas"
          >
            <FiBell className="w-5 h-5" />
          </button>

          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="ml-3 p-2 rounded-lg transition-colors duration-200 cursor-pointer hidden md:inline-flex"
            style={{
              backgroundColor: "var(--pw-accent-soft)",
              color: "var(--pw-accent)",
            }}
            title={theme === "dark-wizard" ? "Switch to Light Mage" : "Switch to Dark Wizard"}
          >
            {theme === "dark-wizard" ? <FiSun className="w-5 h-5" /> : <FiMoon className="w-5 h-5" />}
          </button>

          {/* Wallet Balance Display */}
          <div
            className="ml-3 shrink-0 whitespace-nowrap flex items-center gap-2 px-3 md:px-4 py-2 rounded-full transition-colors duration-300"
            style={{
              backgroundColor: "var(--pw-wallet-bg)",
              border: "1px solid var(--pw-wallet-border)",
              color: "var(--pw-wallet-text)",
            }}
          >
            <span className="font-bold text-sm">&euro; {balance.toFixed(2)}</span>
          </div>
        </header>

        {/* Pagina */}
        {/* no telemóvel: espaço no fim para a barra de baixo (e a do boletim, se houver) não taparem o conteúdo */}
        <main className={`flex-1 overflow-auto md:pb-0 ${items.length > 0 ? "pb-44" : "pb-28"}`}>
          {children}
        </main>

        {/* BOTTOM NAV — Mobile */}
        <div className="md:hidden">
          <BottomNav menuItems={menuItems} />
          <InstallPrompt />
        </div>
        <MobileAppPromo />
      </div>

      {/* Floating Sweat Station Button (no telemóvel, por cima da barra de baixo) */}
      {activeBets.length > 0 && (
        <button
          onClick={toggleSweat}
          className={`fixed ${items.length > 0 ? "bottom-40" : "bottom-28"} right-4 md:bottom-22 md:right-6 z-30 rounded-full w-12 h-12 md:w-14 md:h-14 flex items-center justify-center shadow-lg transition-transform hover:scale-105 active:scale-95 cursor-pointer`}
          style={{
            backgroundColor: "var(--pw-surface-alt)",
            color: "var(--pw-accent)",
            border: "1px solid var(--pw-border)",
            boxShadow: "var(--pw-glow)",
          }}
        >
          <FiActivity className="w-6 h-6" />
          <span
            className="absolute -top-1 -right-1 text-white text-xs font-bold w-5 h-5 rounded-full flex items-center justify-center"
            style={{ backgroundColor: "var(--pw-accent)" }}
          >
            {activeBets.length}
          </span>
        </button>
      )}

      {/* Boletim no telemóvel: barra por cima da navegação, só quando tem seleções */}
      {items.length > 0 && (
        <button
          onClick={toggleSlip}
          className="md:hidden fixed left-1/2 -translate-x-1/2 bottom-24 z-40 w-[92%] max-w-md rounded-2xl px-4 py-3 flex items-center justify-between shadow-xl"
          style={{ backgroundColor: "var(--pw-accent)", color: "#fff", boxShadow: "var(--pw-glow-accent)" }}
        >
          <span className="flex items-center gap-2 font-semibold">
            <FiFileText className="w-5 h-5" />
            Boletim · {items.length} {items.length === 1 ? "seleção" : "seleções"}
          </span>
          <span className="font-bold">@ {totalOdds.toFixed(2)} →</span>
        </button>
      )}

      {/* Floating Bet Slip Button (computador) */}
      <button
        onClick={toggleSlip}
        className="hidden md:flex fixed md:bottom-6 md:right-6 z-30 rounded-full w-14 h-14 items-center justify-center shadow-lg transition-transform hover:scale-105 active:scale-95 cursor-pointer"
        style={{
          backgroundColor: "var(--pw-accent)",
          color: "var(--pw-accent-text)",
          boxShadow: "var(--pw-glow-accent)",
        }}
      >
        <FiFileText className="w-6 h-6" />
        {items.length > 0 && (
          <span
            className="absolute -top-1 -right-1 text-white text-xs font-bold w-5 h-5 rounded-full flex items-center justify-center"
            style={{ backgroundColor: "var(--pw-danger)" }}
          >
            {items.length}
          </span>
        )}
      </button>

      {/* Bet Slip Panel */}
      <BetSlip />

      {/* Sweat Station Panel */}
      <SweatStationPanel />

      {/* Live Bet Notifications */}
      <NotificationPanel />
    </div>
  );
};

export default MainLayout;
