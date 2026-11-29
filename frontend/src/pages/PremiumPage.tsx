import { API_URL } from "../lib/api";
import { useState } from "react";
import { useUser } from "@/context/UserContext";
import { FiCheck, FiZap, FiClock, FiCalendar } from "react-icons/fi";

const PLANS = [
  {
    id: "weekly",
    label: "Semanal",
    price: "€2.99",
    period: "/ semana",
    description: "Experimenta sem compromisso",
    highlighted: false,
  },
  {
    id: "monthly",
    label: "Mensal",
    price: "€7.99",
    period: "/ mês",
    description: "O mais popular",
    highlighted: true,
  },
  {
    id: "yearly",
    label: "Anual",
    price: "€59.99",
    period: "/ ano",
    description: "Poupa 37% vs mensal",
    highlighted: false,
  },
];

const FEATURES_FREE = [
  "Análise de props (últimos 10 jogos)",
  "Histórico de jogador",
  "Bet slip",
  "Live scoreboard",
];

const FEATURES_PREMIUM = [
  "Análise de props avançada (20 jogos / season)",
  "Filtro com / sem colegas em campo",
  "Tudo do plano gratuito",
];

function getRemainingTime(expiresAt: string): { days: number; hours: number; minutes: number; total_ms: number } {
  const diff = new Date(expiresAt).getTime() - Date.now();
  if (diff <= 0) return { days: 0, hours: 0, minutes: 0, total_ms: 0 };
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));
  const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
  return { days, hours, minutes, total_ms: diff };
}

function RemainingBadge({ expiresAt }: { expiresAt: string }) {
  const { days, hours, minutes } = getRemainingTime(expiresAt);

  let label = "";
  let urgency: "ok" | "soon" | "critical" = "ok";

  if (days > 7) {
    label = `${days} dias restantes`;
    urgency = "ok";
  } else if (days > 1) {
    label = `${days} dias e ${hours}h restantes`;
    urgency = "soon";
  } else if (days === 1) {
    label = `1 dia e ${hours}h restantes`;
    urgency = "soon";
  } else if (hours > 0) {
    label = `${hours}h ${minutes}min restantes`;
    urgency = "critical";
  } else {
    label = `${minutes} minutos restantes`;
    urgency = "critical";
  }

  const colors = {
    ok: { bg: "var(--pw-success-bg)", text: "var(--pw-success-text)" },
    soon: { bg: "var(--pw-warning-bg)", text: "var(--pw-warning-text)" },
    critical: { bg: "var(--pw-danger-bg)", text: "var(--pw-danger-text)" },
  };

  return (
    <span
      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium"
      style={{ backgroundColor: colors[urgency].bg, color: colors[urgency].text }}
    >
      <FiClock size={13} />
      {label}
    </span>
  );
}

export default function PremiumPage() {
  const { user, isPremium } = useUser();
  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState("");

  const handleUpgrade = async (planId: string) => {
    setLoading(planId);
    setError("");
    try {
      const res = await fetch(`${API_URL}/payments/checkout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ plan: planId }),
      });
      if (!res.ok) {
        const data = await res.json();
        setError(data.detail || "Erro ao iniciar pagamento");
        return;
      }
      const { url } = await res.json();
      window.location.href = url;
    } catch {
      setError("Erro de ligação ao servidor");
    } finally {
      setLoading(null);
    }
  };

  const handleManage = async () => {
    setLoading("portal");
    try {
      const res = await fetch(`${API_URL}/payments/portal`, {
        method: "POST",
        credentials: "include",
      });
      const { url } = await res.json();
      window.location.href = url;
    } catch {
      setError("Erro ao abrir portal");
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="min-h-screen p-6 md:p-10" style={{ backgroundColor: "var(--pw-bg)" }}>
      {/* Header */}
      <div className="max-w-3xl mx-auto text-center mb-10">
        <div
          className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium mb-4"
          style={{ backgroundColor: "var(--pw-accent-subtle)", color: "var(--pw-accent)" }}
        >
          <FiZap size={14} />
          PropWizard Premium
        </div>
        <h1 className="text-3xl font-bold mb-3" style={{ color: "var(--pw-text)" }}>
          {isPremium ? "A tua subscrição" : "Desbloqueia análise avançada"}
        </h1>
        <p className="text-base" style={{ color: "var(--pw-text-muted)" }}>
          {isPremium
            ? "Tens acesso completo a todas as ferramentas premium."
            : "Acede a todas as ferramentas de análise para tomares melhores decisões."}
        </p>
      </div>

      {/* Card premium activo */}
      {isPremium && (
        <div className="max-w-lg mx-auto mb-10">
          <div
            className="rounded-2xl border p-8"
            style={{ backgroundColor: "var(--pw-card)", borderColor: "var(--pw-accent)" }}
          >
            {/* Status */}
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center gap-3">
                <div
                  className="rounded-full p-2.5"
                  style={{ backgroundColor: "var(--pw-accent-subtle)" }}
                >
                  <FiZap size={20} style={{ color: "var(--pw-accent)" }} />
                </div>
                <div>
                  <p className="font-bold text-lg" style={{ color: "var(--pw-text)" }}>
                    Premium activo
                  </p>
                  <p className="text-xs" style={{ color: "var(--pw-text-muted)" }}>
                    {user?.email}
                  </p>
                </div>
              </div>
              <span
                className="px-3 py-1 rounded-full text-xs font-bold uppercase"
                style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
              >
                Activo
              </span>
            </div>

            {/* Tempo restante */}
            {user?.subscription_expires_at ? (
              <div
                className="rounded-xl p-4 mb-6"
                style={{ backgroundColor: "var(--pw-bg)" }}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-medium" style={{ color: "var(--pw-text-muted)" }}>
                    Tempo restante
                  </span>
                  <RemainingBadge expiresAt={user.subscription_expires_at} />
                </div>
                <div className="flex items-center gap-2 text-sm" style={{ color: "var(--pw-text-secondary)" }}>
                  <FiCalendar size={13} />
                  Renova / expira a{" "}
                  <span className="font-medium" style={{ color: "var(--pw-text)" }}>
                    {new Date(user.subscription_expires_at).toLocaleDateString("pt-PT", {
                      day: "numeric",
                      month: "long",
                      year: "numeric",
                    })}
                  </span>
                </div>
              </div>
            ) : (
              <div
                className="rounded-xl p-4 mb-6 text-sm"
                style={{ backgroundColor: "var(--pw-bg)", color: "var(--pw-text-muted)" }}
              >
                Data de renovação a ser sincronizada...
              </div>
            )}

            {/* Features incluídas */}
            <div className="mb-6">
              <p className="text-xs font-semibold uppercase tracking-wide mb-3" style={{ color: "var(--pw-text-muted)" }}>
                Incluído na tua subscrição
              </p>
              <ul className="space-y-2">
                {[...FEATURES_FREE, ...FEATURES_PREMIUM].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm" style={{ color: "var(--pw-text-secondary)" }}>
                    <FiCheck size={14} style={{ color: "var(--pw-accent)" }} className="shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
            </div>

            <button
              onClick={handleManage}
              disabled={loading === "portal"}
              className="w-full py-3 rounded-xl text-sm font-semibold transition-opacity hover:opacity-80 disabled:opacity-50"
              style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
            >
              {loading === "portal" ? "A carregar..." : "Gerir subscrição"}
            </button>
          </div>
        </div>
      )}

      {/* Planos para quem não é premium */}
      {!isPremium && (
        <>
          <div className="max-w-3xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-4 mb-10">
            {PLANS.map((plan) => (
              <div
                key={plan.id}
                className="rounded-xl border p-6 flex flex-col gap-4 relative"
                style={{
                  backgroundColor: plan.highlighted ? "var(--pw-accent)" : "var(--pw-card)",
                  borderColor: plan.highlighted ? "var(--pw-accent)" : "var(--pw-border)",
                  color: plan.highlighted ? "#fff" : "var(--pw-text)",
                }}
              >
                {plan.highlighted && (
                  <div
                    className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 rounded-full text-xs font-bold bg-white"
                    style={{ color: "var(--pw-accent)" }}
                  >
                    MAIS POPULAR
                  </div>
                )}
                <div>
                  <p className="font-semibold text-lg">{plan.label}</p>
                  <p className="text-xs opacity-70">{plan.description}</p>
                </div>
                <div className="flex items-end gap-1">
                  <span className="text-3xl font-bold">{plan.price}</span>
                  <span className="text-sm opacity-70 mb-1">{plan.period}</span>
                </div>
                <button
                  onClick={() => handleUpgrade(plan.id)}
                  disabled={loading === plan.id}
                  className="w-full py-2.5 rounded-lg text-sm font-semibold transition-opacity hover:opacity-80 disabled:opacity-50"
                  style={{
                    backgroundColor: plan.highlighted ? "#fff" : "var(--pw-accent)",
                    color: plan.highlighted ? "var(--pw-accent)" : "#fff",
                  }}
                >
                  {loading === plan.id ? "A redirecionar..." : "Escolher plano"}
                </button>
              </div>
            ))}
          </div>

          {error && (
            <p className="text-center text-sm mb-6" style={{ color: "var(--pw-danger-text)" }}>
              {error}
            </p>
          )}

          {/* Comparação free vs premium */}
          <div className="max-w-2xl mx-auto grid grid-cols-2 gap-4">
            <div
              className="rounded-xl border p-5"
              style={{ backgroundColor: "var(--pw-card)", borderColor: "var(--pw-border)" }}
            >
              <p
                className="font-semibold mb-3 text-sm uppercase tracking-wide"
                style={{ color: "var(--pw-text-muted)" }}
              >
                Gratuito
              </p>
              <ul className="space-y-2">
                {FEATURES_FREE.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm" style={{ color: "var(--pw-text-secondary)" }}>
                    <FiCheck size={15} className="mt-0.5 shrink-0" style={{ color: "var(--pw-success-text)" }} />
                    {f}
                  </li>
                ))}
              </ul>
            </div>

            <div
              className="rounded-xl border p-5"
              style={{ backgroundColor: "var(--pw-card)", borderColor: "var(--pw-accent)" }}
            >
              <p
                className="font-semibold mb-3 text-sm uppercase tracking-wide"
                style={{ color: "var(--pw-accent)" }}
              >
                Premium
              </p>
              <ul className="space-y-2">
                {FEATURES_PREMIUM.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm" style={{ color: "var(--pw-text)" }}>
                    <FiZap size={15} className="mt-0.5 shrink-0" style={{ color: "var(--pw-accent)" }} />
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
