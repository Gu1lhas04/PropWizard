import { API_URL } from "../lib/api";
import { useEffect, useState } from "react";

interface StatBlock {
  pts: number;
  ast: number;
  reb: number;
  fga: number;
  min: number;
}

interface TeammateData {
  id: number;
  name: string;
  image: string;
  position: string | null;
  is_next_man_up: boolean;
  with_star: StatBlock;
  without_star: StatBlock;
  delta: StatBlock;
  delta_pct: StatBlock;
  games_with: number;
  games_without: number;
}

interface DominoData {
  star_player: {
    id: number;
    name: string;
    image: string;
    position: string | null;
  };
  sample_size: {
    games_with: number;
    games_without: number;
  };
  teammates: TeammateData[];
}

interface DominoEffectProps {
  playerId: number;
  playerName: string;
}

export default function DominoEffect({ playerId, playerName }: DominoEffectProps) {
  const [data, setData] = useState<DominoData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetch(`${API_URL}/stats/player/${playerId}/domino-effect`)
      .then((res) => {
        if (!res.ok) throw new Error("Erro ao carregar dados");
        return res.json();
      })
      .then((d) => setData(d))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [playerId]);

  if (loading) {
    return (
      <div className="text-center py-8" style={{ color: "var(--pw-text-muted)" }}>
        A carregar...
      </div>
    );
  }

  if (error || !data) return null;

  const nmu = data.teammates.find((t) => t.is_next_man_up);
  if (!nmu) return null;

  const statLabels: { key: keyof StatBlock; label: string }[] = [
    { key: "min", label: "MIN" },
    { key: "pts", label: "PTS" },
    { key: "reb", label: "REB" },
    { key: "ast", label: "AST" },
  ];

  return (
    <div
      className="rounded-xl p-4"
      style={{
        backgroundColor: "var(--pw-surface)",
        border: "1px solid var(--pw-accent)",
        boxShadow: "var(--pw-glow-accent)",
      }}
    >
      {/* Header */}
      <div className="flex items-center gap-3 mb-3">
        <img
          src={nmu.image}
          alt={nmu.name}
          className="w-12 h-12 rounded-full object-cover"
          style={{ border: "2px solid var(--pw-accent)" }}
        />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className="text-xs px-2 py-0.5 rounded-full font-bold"
              style={{
                backgroundColor: "var(--pw-accent)",
                color: "var(--pw-accent-text)",
              }}
            >
              NEXT MAN UP
            </span>
          </div>
          <span className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>
            {nmu.name}
          </span>
          {nmu.position && (
            <span
              className="ml-2 text-xs px-1.5 py-0.5 rounded-full font-medium"
              style={{
                backgroundColor: "var(--pw-blue-soft)",
                color: "var(--pw-blue-text)",
              }}
            >
              {nmu.position}
            </span>
          )}
        </div>
      </div>

      {/* Subtitle */}
      <p className="text-xs mb-3" style={{ color: "var(--pw-text-muted)" }}>
        Em {nmu.games_without} jogos sem {playerName}:
      </p>

      {/* Stats row */}
      <div className="grid grid-cols-4 gap-2">
        {statLabels.map(({ key, label }) => {
          const delta = nmu.delta[key];
          const isPositive = delta > 0;
          const isNegative = delta < 0;
          return (
            <div
              key={key}
              className="rounded-lg p-2 text-center"
              style={{ backgroundColor: "var(--pw-surface-alt)" }}
            >
              <div className="text-xs font-medium mb-1" style={{ color: "var(--pw-text-muted)" }}>
                {label}
              </div>
              <div className="text-sm font-bold" style={{ color: "var(--pw-text)" }}>
                {nmu.without_star[key]}
              </div>
              <div
                className="text-xs font-semibold"
                style={{
                  color: isPositive
                    ? "var(--pw-success-text)"
                    : isNegative
                    ? "var(--pw-danger-text)"
                    : "var(--pw-text-muted)",
                }}
              >
                {isPositive ? "+" : ""}
                {delta}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
