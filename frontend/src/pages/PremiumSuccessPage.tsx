import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { FiZap } from "react-icons/fi";

export default function PremiumSuccessPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();

  useEffect(() => {
    // Novo tier: voltar a pedir o utilizador e tudo o que dependia do plano
    qc.invalidateQueries();
    const t = setTimeout(() => navigate("/dashboard"), 4000);
    return () => clearTimeout(t);
  }, [qc, navigate]);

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
