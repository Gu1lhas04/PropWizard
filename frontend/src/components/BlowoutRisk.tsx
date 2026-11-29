import { API_URL } from "../lib/api";
import { useEffect, useState } from "react";

interface FactorDetail {
  score: number;
  [key: string]: number;
}

interface BlowoutRiskData {
  game_id: number;
  home_team: { id: number; name: string; image: string | null };
  visitor_team: { id: number; name: string; image: string | null };
  blowout_risk_pct: number;
  risk_label: string;
  factors: {
    win_pct_gap: FactorDetail & { home_win_pct: number; visitor_win_pct: number };
    blowout_history: FactorDetail & { fav_blowout_win_pct: number; dog_blowout_loss_pct: number };
    net_ppg_gap: FactorDetail & { home_net_ppg: number; visitor_net_ppg: number };
    home_advantage: FactorDetail & { home_margin_home: number; visitor_margin_away: number };
    recent_form: FactorDetail & { home_last10_pct: number; visitor_last10_pct: number };
  };
  avg_margin: number;
  sample_size: number;
}

interface BlowoutRiskProps {
  gameId: number | string;
}

const FACTOR_META: { key: keyof BlowoutRiskData["factors"]; label: string; weight: string }[] = [
  { key: "win_pct_gap", label: "Win% Gap", weight: "30%" },
  { key: "blowout_history", label: "Blowout History", weight: "25%" },
  { key: "net_ppg_gap", label: "Net PPG Gap", weight: "20%" },
  { key: "recent_form", label: "Recent Form", weight: "15%" },
  { key: "home_advantage", label: "Home Advantage", weight: "10%" },
];

function formatFactorDetail(key: string, factor: FactorDetail, data: BlowoutRiskData): string {
  const home = data.home_team.name.split(" ").pop();
  const visitor = data.visitor_team.name.split(" ").pop();

  switch (key) {
    case "win_pct_gap": {
      const f = factor as BlowoutRiskData["factors"]["win_pct_gap"];
      return `${home} ${(f.home_win_pct * 100).toFixed(0)}% vs ${visitor} ${(f.visitor_win_pct * 100).toFixed(0)}%`;
    }
    case "blowout_history": {
      const f = factor as BlowoutRiskData["factors"]["blowout_history"];
      return `Fav wins 15+: ${f.fav_blowout_win_pct}% | Dog losses 15+: ${f.dog_blowout_loss_pct}%`;
    }
    case "net_ppg_gap": {
      const f = factor as BlowoutRiskData["factors"]["net_ppg_gap"];
      const hSign = f.home_net_ppg >= 0 ? "+" : "";
      const vSign = f.visitor_net_ppg >= 0 ? "+" : "";
      return `${home} ${hSign}${f.home_net_ppg} vs ${visitor} ${vSign}${f.visitor_net_ppg}`;
    }
    case "home_advantage": {
      const f = factor as BlowoutRiskData["factors"]["home_advantage"];
      const hSign = f.home_margin_home >= 0 ? "+" : "";
      const vSign = f.visitor_margin_away >= 0 ? "+" : "";
      return `${home} home ${hSign}${f.home_margin_home} | ${visitor} away ${vSign}${f.visitor_margin_away}`;
    }
    case "recent_form": {
      const f = factor as BlowoutRiskData["factors"]["recent_form"];
      return `Last 10: ${home} ${(f.home_last10_pct * 100).toFixed(0)}% vs ${visitor} ${(f.visitor_last10_pct * 100).toFixed(0)}%`;
    }
    default:
      return "";
  }
}

function getScoreColor(score: number): string {
  if (score >= 65) return "var(--pw-danger-text)";
  if (score >= 40) return "var(--pw-yellow-text)";
  return "var(--pw-success-text)";
}

export default function BlowoutRisk({ gameId }: BlowoutRiskProps) {
  const [data, setData] = useState<BlowoutRiskData | null>(null);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetch(`${API_URL}/games/${gameId}/blowout-risk`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed");
        return res.json();
      })
      .then((d) => setData(d))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [gameId]);

  if (loading || !data) return null;

  const riskPct = data.blowout_risk_pct;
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
      className="mt-2 px-4 py-3 rounded-lg"
      style={{ backgroundColor: "var(--pw-surface-alt)" }}
    >
      {/* Header row */}
      <div
        className="flex items-center justify-between gap-2 cursor-pointer select-none"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-bold uppercase tracking-wide" style={{ color: "var(--pw-text-muted)" }}>
            Blowout Risk
          </span>
          <span
            className="text-xs font-bold px-2 py-0.5 rounded-full"
            style={{ backgroundColor: riskBg, color: riskColor }}
          >
            {label}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-bold" style={{ color: riskColor }}>
            {riskPct}%
          </span>
          <span
            className="text-xs transition-transform duration-200"
            style={{
              color: "var(--pw-text-muted)",
              transform: expanded ? "rotate(180deg)" : "rotate(0deg)",
            }}
          >
            ▼
          </span>
        </div>
      </div>

      {/* Progress bar */}
      <div
        className="w-full h-2 rounded-full mt-2 overflow-hidden"
        style={{ backgroundColor: "var(--pw-progress-bg)" }}
      >
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{
            width: `${Math.min(riskPct, 100)}%`,
            backgroundColor: riskColor,
          }}
        />
      </div>

      {/* Expandable factor breakdown */}
      {expanded && data.factors && (
        <div className="mt-3 space-y-2.5">
          {FACTOR_META.map(({ key, label: factorLabel, weight }) => {
            const factor = data.factors[key];
            if (!factor) return null;
            const scoreColor = getScoreColor(factor.score);

            return (
              <div key={key}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1.5">
                    <span className="text-xs font-semibold" style={{ color: "var(--pw-text-secondary)" }}>
                      {factorLabel}
                    </span>
                    <span className="text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
                      ({weight})
                    </span>
                  </div>
                  <span className="text-xs font-bold" style={{ color: scoreColor }}>
                    {factor.score.toFixed(0)}
                  </span>
                </div>
                {/* Mini progress bar */}
                <div
                  className="w-full h-1.5 rounded-full overflow-hidden mt-0.5"
                  style={{ backgroundColor: "var(--pw-progress-bg)" }}
                >
                  <div
                    className="h-full rounded-full transition-all duration-300"
                    style={{
                      width: `${Math.min(factor.score, 100)}%`,
                      backgroundColor: scoreColor,
                    }}
                  />
                </div>
                <span className="text-[11px] block mt-0.5" style={{ color: "var(--pw-text-muted)" }}>
                  {formatFactorDetail(key, factor, data)}
                </span>
              </div>
            );
          })}

          {/* Sample size footer */}
          <div className="flex justify-between pt-1.5 border-t" style={{ borderColor: "var(--pw-border)" }}>
            <span className="text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
              Avg margin: {data.avg_margin} pts
            </span>
            <span className="text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
              Sample: {data.sample_size} games
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
