import { API_URL } from "../lib/api";
import { useEffect, useState } from "react";

interface Beneficiary {
  id: number;
  name: string;
  image: string | null;
  normal_min: number;
  blowout_min: number;
  delta: number;
}

interface BlowoutBenchData {
  player_id: number;
  player_name: string;
  normal_games: { count: number; avg_min: number };
  blowout_games: { count: number; avg_min: number };
  min_delta: number;
  risk_label: string;
  bench_beneficiaries: Beneficiary[];
}

interface BlowoutBenchProps {
  playerId: number;
}

export default function BlowoutBench({ playerId }: BlowoutBenchProps) {
  const [data, setData] = useState<BlowoutBenchData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${API_URL}/stats/player/${playerId}/blowout-bench`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed");
        return res.json();
      })
      .then((d) => setData(d))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [playerId]);

  if (loading) {
    return (
      <div className="text-center py-6" style={{ color: "var(--pw-text-muted)" }}>
        A carregar...
      </div>
    );
  }

  if (!data || (data.blowout_games.count === 0 && data.normal_games.count === 0)) return null;

  const label = data.risk_label;
  const riskColor =
    label === "ALTO"
      ? "var(--pw-danger-text)"
      : label === "MEDIO" || label === "MÉDIO"
      ? "var(--pw-yellow-text)"
      : "var(--pw-success-text)";
  const riskBg =
    label === "ALTO"
      ? "var(--pw-red-soft)"
      : label === "MEDIO" || label === "MÉDIO"
      ? "var(--pw-yellow-soft)"
      : "var(--pw-green-soft)";

  return (
    <div
      className="rounded-xl p-4"
      style={{
        backgroundColor: "var(--pw-surface)",
        border: "1px solid var(--pw-border)",
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span
            className="text-xs px-2 py-0.5 rounded-full font-bold"
            style={{
              backgroundColor: "var(--pw-amber-soft)",
              color: "var(--pw-amber-text)",
            }}
          >
            BLOWOUT BENCH
          </span>
          <span
            className="text-[10px] font-bold px-1.5 py-0.5 rounded-full"
            style={{ backgroundColor: riskBg, color: riskColor }}
          >
            {label}
          </span>
        </div>
      </div>

      {/* Delta display */}
      <div className="grid grid-cols-3 gap-2 mb-3">
        <div className="rounded-lg p-2 text-center" style={{ backgroundColor: "var(--pw-surface-alt)" }}>
          <div className="text-[10px] font-medium mb-1" style={{ color: "var(--pw-text-muted)" }}>
            Normal ({data.normal_games.count}g)
          </div>
          <div className="text-sm font-bold" style={{ color: "var(--pw-text)" }}>
            {data.normal_games.avg_min} min
          </div>
        </div>
        <div className="rounded-lg p-2 text-center" style={{ backgroundColor: "var(--pw-surface-alt)" }}>
          <div className="text-[10px] font-medium mb-1" style={{ color: "var(--pw-text-muted)" }}>
            Blowout ({data.blowout_games.count}g)
          </div>
          <div className="text-sm font-bold" style={{ color: "var(--pw-text)" }}>
            {data.blowout_games.avg_min} min
          </div>
        </div>
        <div className="rounded-lg p-2 text-center" style={{ backgroundColor: "var(--pw-surface-alt)" }}>
          <div className="text-[10px] font-medium mb-1" style={{ color: "var(--pw-text-muted)" }}>
            Delta
          </div>
          <div
            className="text-sm font-bold"
            style={{ color: data.min_delta < 0 ? "var(--pw-danger-text)" : "var(--pw-success-text)" }}
          >
            {data.min_delta > 0 ? "+" : ""}
            {data.min_delta}
          </div>
        </div>
      </div>

      {/* Beneficiaries */}
      {data.bench_beneficiaries.length > 0 && (
        <>
          <div className="text-[10px] font-bold uppercase tracking-wide mb-2" style={{ color: "var(--pw-text-muted)" }}>
            Quem ganha minutos
          </div>
          <div className="space-y-1.5">
            {data.bench_beneficiaries.map((b) => (
              <div
                key={b.id}
                className="flex items-center gap-2 rounded-lg px-2 py-1.5"
                style={{ backgroundColor: "var(--pw-surface-alt)" }}
              >
                {b.image && (
                  <img
                    src={b.image}
                    alt={b.name}
                    className="w-6 h-6 rounded-full object-cover"
                  />
                )}
                <span className="flex-1 text-xs font-medium truncate" style={{ color: "var(--pw-text)" }}>
                  {b.name}
                </span>
                <span className="text-[10px]" style={{ color: "var(--pw-text-muted)" }}>
                  {b.normal_min} → {b.blowout_min}
                </span>
                <span
                  className="text-[10px] font-bold"
                  style={{ color: "var(--pw-success-text)" }}
                >
                  +{b.delta}
                </span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
