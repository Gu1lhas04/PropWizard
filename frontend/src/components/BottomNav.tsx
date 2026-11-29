import { API_URL } from "../lib/api";
import { FiLogOut } from "react-icons/fi";
import { useNavigate, useLocation } from "react-router-dom";
import { motion } from "framer-motion";

interface MenuItem {
  icon: React.ReactNode;
  label: string;
  path: string;
}

interface BottomNavProps {
  menuItems: MenuItem[];
}

export default function BottomNav({ menuItems }: BottomNavProps) {
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = async () => {
    try {
      await fetch(`${API_URL}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
    } catch (e) {
      console.error(e);
    } finally {
      localStorage.removeItem("token");
      navigate("/login");
    }
  };

  return (
    <div
      className="fixed bottom-4 left-1/2 -translate-x-1/2 backdrop-blur-xl flex justify-around py-3 px-6 rounded-3xl shadow-xl md:hidden z-50 w-[90%] max-w-md transition-colors duration-300"
      style={{
        backgroundColor: "var(--pw-sidebar-bg)",
        border: "1px solid var(--pw-sidebar-border)",
        color: "var(--pw-text)",
      }}
    >

      {menuItems.map((item) => {
        const isActive = location.pathname === item.path;

        return (
          <button
            key={item.label}
            onClick={() => navigate(item.path)}
            className="relative flex flex-col items-center text-xs font-medium"
          >
            {/* Icone com animacao */}
            <motion.div
              whileTap={{ scale: 0.8 }}
              className="text-2xl transition"
              style={{ color: isActive ? "var(--pw-accent)" : "var(--pw-text-muted)" }}
            >
              {item.icon}
            </motion.div>

            {/* Label */}
            <span style={{ color: isActive ? "var(--pw-accent)" : "var(--pw-text-muted)" }}>
              {item.label}
            </span>

            {/* Indicador ativo */}
            {isActive && (
              <motion.div
                layoutId="activeIndicator"
                className="absolute -bottom-2 w-1.5 h-1.5 rounded-full"
                style={{ backgroundColor: "var(--pw-accent)" }}
              />
            )}
          </button>
        );
      })}

      {/* Logout */}
      <button
        onClick={handleLogout}
        className="flex flex-col items-center text-xs font-medium transition"
        style={{ color: "var(--pw-danger)" }}
      >
        <motion.div whileTap={{ scale: 0.8 }} className="text-2xl">
          <FiLogOut />
        </motion.div>
        <span>Logout</span>
      </button>
    </div>
  );
}
