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
      await fetch("http://localhost:8082/api/auth/logout", {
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
    <div className="fixed bottom-4 left-1/2 -translate-x-1/2 
                    bg-gray-900/80 backdrop-blur-xl
                    text-white flex justify-around 
                    py-3 px-6 rounded-3xl shadow-xl md:hidden z-50 
                    border border-white/10 w-[90%] max-w-md">

      {menuItems.map((item) => {
        const isActive = location.pathname === item.path;

        return (
          <button
            key={item.label}
            onClick={() => navigate(item.path)}
            className="relative flex flex-col items-center text-xs font-medium"
          >
            {/* Ícone com animação */}
            <motion.div
              whileTap={{ scale: 0.8 }}
              className={`text-2xl transition ${
                isActive ? "text-blue-400" : "text-gray-300"
              }`}
            >
              {item.icon}
            </motion.div>

            {/* Label */}
            <span className={`${isActive ? "text-blue-400" : "text-gray-400"}`}>
              {item.label}
            </span>

            {/* Indicador ativo */}
            {isActive && (
              <motion.div
                layoutId="activeIndicator"
                className="absolute -bottom-2 w-1.5 h-1.5 rounded-full bg-blue-400"
              />
            )}
          </button>
        );
      })}

      {/* Logout */}
      <button
        onClick={handleLogout}
        className="flex flex-col items-center text-xs font-medium hover:text-red-400 transition"
      >
        <motion.div whileTap={{ scale: 0.8 }} className="text-2xl">
          <FiLogOut />
        </motion.div>
        <span>Logout</span>
      </button>
    </div>
  );
}
