import React from "react";
import Sidebar from "@/pages/Sidebar";
import SearchBarWithResults from "@/pages/SearchBarWithResults";
import BottomNav from "@/components/BottomNav";

import { FiHome, FiUser, FiStar, FiCalendar, FiShield } from "react-icons/fi";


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
  { icon: <FiShield />, label: "Apostas Seguras", path: "/safe-bets" },
];

interface MainLayoutProps {
  children: React.ReactNode;
}

const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  return (
    <div className="flex h-screen w-screen bg-gray-100 overflow-hidden">

      {/* SIDEBAR — Desktop */}
      <div className="hidden md:flex flex-col w-20 z-50">
        <Sidebar menuItems={menuItems} />
      </div>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col overflow-hidden relative">

        {/* Header com Search */}
        <header className="bg-white shadow-sm p-4 z-10">
          <SearchBarWithResults />
        </header>

        {/* Página */}
        <main className="flex-1 overflow-auto pb-20 md:pb-0">
          {children}
        </main>

        {/* BOTTOM NAV — Mobile */}
        <div className="md:hidden">
          <BottomNav menuItems={menuItems} />
        </div>
      </div>

    </div>
  );
};

export default MainLayout;
