import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { FiZap } from "react-icons/fi";
import { useUser } from "@/context/UserContext";

export default function PremiumSuccessPage() {
  const navigate = useNavigate();
  const { refresh } = useUser();

  useEffect(() => {
    // Atualiza o contexto do utilizador para refletir o novo tier
    refresh();
    const t = setTimeout(() => navigate("/dashboard"), 4000);
    return () => clearTimeout(t);
  }, []);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-5 p-6"
      style={{ backgroundColor: "var(--pw-bg)" }}>
      <div className="rounded-full p-5" style={{ backgroundColor: "var(--pw-accent-subtle)" }}>
        <FiZap size={36} style={{ color: "var(--pw-accent)" }} />
      </div>
      <h1 className="text-2xl font-bold" style={{ color: "var(--pw-text)" }}>
        Bem-vindo ao Premium!
      </h1>
      <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>
        A tua subscrição está activa. A redirecionar...
      </p>
    </div>
  );
}
