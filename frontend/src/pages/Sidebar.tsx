import { useLogout } from "../api/session";
import React, { useState } from "react";
import logo from "../assets/logo.png";
import { FiLogOut, FiSmartphone } from "react-icons/fi";
import { MobileAppModal } from "../components/MobileAppPromo";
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
  const [appOpen, setAppOpen] = useState(false);
  const navigate = useNavigate();

  const logout = useLogout();

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
    } catch (error) {
      console.error(error);
    } finally {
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
      className="fixed left-0 top-0 h-full flex flex-col md:flex z-50 shadow-2xl transition-colors duration-300"
      style={{
        backgroundColor: "var(--pw-sidebar-bg)",
        color: "var(--pw-text)",
        borderRight: "1px solid var(--pw-sidebar-border)",
      }}
    >
      {/* Logo / Badge */}
      <div
        className="h-32 flex items-center justify-center"
        style={{ borderBottom: "1px solid var(--pw-sidebar-border)" }}
      >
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
          <div
            key={item.label}
            onClick={() => navigate(item.path)}
            className="flex items-center gap-4 px-4 py-3 rounded-lg cursor-pointer text-white transition-colors duration-150"
            onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = "var(--pw-sidebar-hover)")}
            onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = "transparent")}
          >
            {/* Icone sempre visivel */}
            <span className="text-xl" style={{ color: "var(--pw-accent)" }}>{item.icon}</span>

            {/* Label aparece so quando sidebar expandida */}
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
          </div>
        ))}
      </nav>

      {/* App para telemóvel */}
      <div className="mt-auto px-2">
        <div
          onClick={() => setAppOpen(true)}
          className="flex items-center gap-4 px-4 py-3 rounded-lg cursor-pointer text-white w-full transition-colors duration-150"
          onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = "var(--pw-sidebar-hover)")}
          onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = "transparent")}
          title="App para telemóvel"
        >
          <span className="text-xl shrink-0" style={{ color: "var(--pw-accent)" }}>
            <FiSmartphone />
          </span>
          <AnimatePresence>
            {hovered && (
              <motion.span
                key="app-label"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                transition={{ duration: 0.3, delay: 0.05 * menuItems.length }}
                className="font-medium whitespace-nowrap"
              >
                App para telemóvel
              </motion.span>
            )}
          </AnimatePresence>
        </div>
      </div>
      {appOpen && <MobileAppModal onClose={() => setAppOpen(false)} />}

      {/* Logout */}
      <div className="px-2 py-3">
        <div
          onClick={handleLogout}
          className="flex items-center gap-4 px-4 py-3 rounded-lg cursor-pointer text-white w-full transition-colors duration-150"
          style={{ }}
          onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = "var(--pw-sidebar-hover)")}
          onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = "transparent")}
        >
          <span className="text-xl shrink-0" style={{ color: "var(--pw-danger)" }}>
            <FiLogOut />
          </span>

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
