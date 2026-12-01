import { useState } from "react";
import { createPortal } from "react-dom";
import { useLogout } from "../api/session";
import { FiAward, FiBell, FiGrid, FiLogOut, FiMoon, FiSun, FiX } from "react-icons/fi";
import { useNavigate, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { useTheme } from "@/context/ThemeContext";

interface MenuItem {
  icon: React.ReactNode;
  label: string;
  path: string;
}

interface BottomNavProps {
  menuItems: MenuItem[];
}

// Fixas na barra; o resto vai para o "Mais"
const PRIMARY = ["/dashboard", "/games", "/props-analysis", "/bet-history"];
const LABELS: Record<string, string> = { "/bet-history": "Histórico" };

// No telemóvel, Ligas e Alertas saem do topo e ficam aqui
const EXTRA: MenuItem[] = [
  { icon: <FiAward />, label: "Ligas", path: "/ligas" },
  { icon: <FiBell />, label: "Alertas", path: "/alertas" },
];

export default function BottomNav({ menuItems }: BottomNavProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const logout = useLogout();
  const { theme, toggleTheme } = useTheme();
  const [moreOpen, setMoreOpen] = useState(false);

  const primary = PRIMARY.map((p) => menuItems.find((m) => m.path === p)).filter(Boolean) as MenuItem[];
  const more = [...menuItems.filter((m) => !PRIMARY.includes(m.path)), ...EXTRA];
  const isActive = (path: string) => location.pathname === path || location.pathname.startsWith(path + "/");
  const moreActive = more.some((m) => isActive(m.path));

  const go = (path: string) => {
    setMoreOpen(false);
    navigate(path);
  };

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
    } catch (error) {
      console.error(error);
    } finally {
      navigate("/login");
    }
  };

  const tab = (key: string, icon: React.ReactNode, label: string, active: boolean, onClick: () => void) => (
    <button key={key} onClick={onClick} className="relative flex flex-col items-center text-xs font-medium min-w-[56px]">
      <motion.div whileTap={{ scale: 0.8 }} className="text-2xl transition"
                  style={{ color: active ? "var(--pw-accent)" : "var(--pw-text-muted)" }}>
        {icon}
      </motion.div>
      <span style={{ color: active ? "var(--pw-accent)" : "var(--pw-text-muted)" }}>{label}</span>
      {active && (
        <motion.div layoutId="activeIndicator" className="absolute -bottom-2 w-1.5 h-1.5 rounded-full"
                    style={{ backgroundColor: "var(--pw-accent)" }} />
      )}
    </button>
  );

  return (
    <>
      <div
        className="fixed bottom-4 left-1/2 -translate-x-1/2 backdrop-blur-xl flex justify-around py-3 px-4 rounded-3xl shadow-xl md:hidden z-50 w-[92%] max-w-md transition-colors duration-300"
        style={{ backgroundColor: "var(--pw-sidebar-bg)", border: "1px solid var(--pw-sidebar-border)", color: "var(--pw-text)" }}
      >
        {primary.map((item) => tab(item.path, item.icon, LABELS[item.path] ?? item.label, isActive(item.path), () => go(item.path)))}
        {tab("more", <FiGrid />, "Mais", moreOpen || moreActive, () => setMoreOpen((v) => !v))}
      </div>

      {createPortal(
        <AnimatePresence>
          {moreOpen && (
            <motion.div className="fixed inset-0 z-[60] md:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <div className="absolute inset-0 bg-black/50" onClick={() => setMoreOpen(false)} />
              <motion.div
                className="absolute left-0 right-0 bottom-0 rounded-t-3xl p-5 pb-8"
                style={{ backgroundColor: "var(--pw-surface)", borderTop: "1px solid var(--pw-border)" }}
                initial={{ y: "100%" }} animate={{ y: 0 }} exit={{ y: "100%" }}
                transition={{ type: "tween", duration: 0.2 }}
              >
                <div className="flex items-center justify-between mb-4">
                  <p className="font-bold" style={{ color: "var(--pw-text)" }}>Mais</p>
                  <button onClick={() => setMoreOpen(false)} aria-label="Fechar" style={{ color: "var(--pw-text-muted)" }}><FiX size={20} /></button>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  {more.map((item) => (
                    <button
                      key={item.path}
                      onClick={() => go(item.path)}
                      className="flex flex-col items-center gap-1.5 rounded-2xl py-3 text-xs font-medium"
                      style={{
                        backgroundColor: isActive(item.path) ? "var(--pw-accent-subtle)" : "var(--pw-surface-alt)",
                        color: isActive(item.path) ? "var(--pw-accent)" : "var(--pw-text)",
                      }}
                    >
                      <span className="text-2xl" style={{ color: "var(--pw-accent)" }}>{item.icon}</span>
                      {item.label}
                    </button>
                  ))}
                  <button onClick={toggleTheme} className="flex flex-col items-center gap-1.5 rounded-2xl py-3 text-xs font-medium"
                          style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text)" }}>
                    <span className="text-2xl" style={{ color: "var(--pw-accent)" }}>{theme === "dark-wizard" ? <FiSun /> : <FiMoon />}</span>
                    {theme === "dark-wizard" ? "Tema claro" : "Tema escuro"}
                  </button>
                  <button onClick={handleLogout} className="flex flex-col items-center gap-1.5 rounded-2xl py-3 text-xs font-medium"
                          style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-danger)" }}>
                    <span className="text-2xl"><FiLogOut /></span>
                    Logout
                  </button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>,
        document.body,
      )}
    </>
  );
}
