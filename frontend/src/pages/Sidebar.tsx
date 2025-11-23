import React, { useState } from "react";
import logo from "../assets/logo.png";
import { FiLogOut } from "react-icons/fi";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";

interface MenuItem {
  icon: React.ReactNode;
  label: string;
  path: string;
}

interface SidebarProps {
  menuItems: MenuItem[];
}

const Sidebar: React.FC<SidebarProps> = ({ menuItems }) => {
  const [hovered, setHovered] = useState(false);
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      await fetch("http://localhost:8082/api/auth/logout", {
        method: "POST",
        credentials: "include",
      });
    } catch (error) {
      console.error(error);
    } finally {
      localStorage.removeItem("token");
      navigate("/login");
    }
  };

  // Variants para labels do menu
  const labelVariants = {
    hidden: { opacity: 0, x: -10 },
    visible: (i: number) => ({
      opacity: 1,
      x: 0,
      transition: { delay: i * 0.05 },
    }),
    exit: { opacity: 0, x: -10, transition: { duration: 0.2 } },
  };

  return (
    <motion.aside
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      animate={{ width: hovered ? 320 : 80 }}
      transition={{ duration: 0.5, ease: "easeInOut" }}
      className="fixed left-0 top-0 h-full flex flex-col bg-gray-800 text-white md:flex z-50 shadow-2xl"
    >
      {/* Logo / Badge */}
      <div className="h-32 flex items-center justify-center border-b border-gray-700">
        <motion.div
          className="flex items-center justify-center relative overflow-hidden"
          initial={{ width: 80, height: 76 }}
          animate={{
            width: hovered ? 200 : 80,
            height: hovered ? 180 : 76,
          }}
          transition={{ duration: 0.5, ease: "easeInOut" }}
        >
          <img src={logo} alt="PropWizard" className="h-full w-full object-contain drop-shadow-md" />
        </motion.div>
      </div>

      {/* Menu */}
      <nav className="flex-1 p-2 space-y-2">
        {menuItems.map((item, index) => (
          <motion.div
            key={item.label}
            onClick={() => navigate(item.path)}
            className="flex items-center gap-4 px-4 py-3 rounded-lg cursor-pointer text-white hover:bg-gray-700"
          >
            {/* Ícone sempre visível */}
            <span className="text-xl">{item.icon}</span>

            {/* Label aparece só quando sidebar expandida */}
            <AnimatePresence>
              {hovered && (
                <motion.span
                  key={item.label}
                  custom={index}
                  initial="hidden"
                  animate="visible"
                  exit="exit"
                  variants={labelVariants}
                  className="font-medium"
                >
                  {item.label}
                </motion.span>
              )}
            </AnimatePresence>
          </motion.div>
        ))}
      </nav>

      {/* Logout */}
      <div className="mt-auto px-2 py-3">
        {/** Botão Logout com ícone sempre alinhado à esquerda **/}
        <div onClick={handleLogout} className="flex items-center gap-4 px-4 py-3 rounded-lg cursor-pointer text-white hover:bg-gray-700 w-full">
          {/* Ícone sempre visível */}
          <span className="text-xl shrink-0">
            <FiLogOut />
          </span>

          {/* Label animado igual aos outros itens do menu */}
          <AnimatePresence>
            {hovered && (
              <motion.span
                key="logout-label"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                transition={{ duration: 0.3, delay: 0.05 * menuItems.length }}
                className="font-medium"
              >
                Logout
              </motion.span>
            )}
          </AnimatePresence>
        </div>
      </div>



    </motion.aside>
  );
};

export default Sidebar;
