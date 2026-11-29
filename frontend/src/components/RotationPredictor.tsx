import { API_URL } from "../lib/api";
import { useEffect, useState } from "react";

interface RotationData {
  player_id: number;
  player_name: string;
  predicted_min: number;
  trend: "up" | "down" | "stable";
  last_5_avg: number;
  last_10_avg: number;
  season_avg: number;
  vs_opponent_avg: number | null;
  vs_opponent_games: number;
  next_opponent: string | null;
}

interface RotationPredictorProps {
  playerId: number;
}

export default function RotationPredictor({ playerId }: RotationPredictorProps) {
  const [data, setData] = useState<RotationData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${API_URL}/stats/player/${playerId}/rotation-predictor`)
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

  if (!data) return null;

  const trendIcon = data.trend === "up" ? "\u2191" : data.trend === "down" ? "\u2193" : "\u2192";
  const trendColor =
    data.trend === "up"
      ? "var(--pw-success-text)"
      : data.trend === "down"
      ? "var(--pw-danger-text)"
      : "var(--pw-text-muted)";
  const trendLabel =
    data.trend === "up" ? "A subir" : data.trend === "down" ? "A descer" : "Estável";

  const statItems = [
    { label: "Last 5", value: data.last_5_avg },
    { label: "Last 10", value: data.last_10_avg },
    { label: "Season", value: data.season_avg },
  ];

  if (data.vs_opponent_avg !== null && data.vs_opponent_games > 0) {
    statItems.push({
      label: `vs ${data.next_opponent ?? "OPP"} (${data.vs_opponent_games}g)`,
      value: data.vs_opponent_avg,
    });
  }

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
              backgroundColor: "var(--pw-purple-soft)",
              color: "var(--pw-purple-text)",
            }}
          >
            ROTATION PREDICTOR
          </span>
        </div>
        <div className="flex items-center gap-1">
          <span className="text-lg font-bold" style={{ color: trendColor }}>
            {trendIcon}
          </span>
          <span className="text-xs font-medium" style={{ color: trendColor }}>
            {trendLabel}
          </span>
        </div>
      </div>

      {/* Predicted minutes */}
      <div className="text-center mb-3">
        <div className="text-3xl font-black" style={{ color: "var(--pw-text)" }}>
          {data.predicted_min}
        </div>
        <div className="text-xs" style={{ color: "var(--pw-text-muted)" }}>
          minutos previstos
        </div>
      </div>

      {/* Stat comparisons */}
      <div className={`grid gap-2 ${statItems.length === 4 ? "grid-cols-4" : "grid-cols-3"}`}>
        {statItems.map(({ label, value }) => (
          <div
            key={label}
            className="rounded-lg p-2 text-center"
            style={{ backgroundColor: "var(--pw-surface-alt)" }}
          >
            <div className="text-[10px] font-medium mb-1" style={{ color: "var(--pw-text-muted)" }}>
              {label}
            </div>
            <div className="text-sm font-bold" style={{ color: "var(--pw-text)" }}>
              {value}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
