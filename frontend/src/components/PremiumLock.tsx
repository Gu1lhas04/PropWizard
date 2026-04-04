import { useNavigate } from "react-router-dom";
import { FiLock } from "react-icons/fi";

interface PremiumLockProps {
  message?: string;
}

export function PremiumLock({ message = "Esta funcionalidade requer plano Premium" }: PremiumLockProps) {
  const navigate = useNavigate();
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-6 px-4 rounded-xl border"
      style={{ backgroundColor: "var(--pw-card)", borderColor: "var(--pw-border)", color: "var(--pw-text-muted)" }}>
      <FiLock size={22} style={{ color: "var(--pw-accent)" }} />
      <p className="text-sm text-center">{message}</p>
      <button
        onClick={() => navigate("/premium")}
        className="px-4 py-1.5 rounded-lg text-sm font-semibold hover:opacity-80 transition-opacity"
        style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
      >
        Ver planos
      </button>
    </div>
  );
}
