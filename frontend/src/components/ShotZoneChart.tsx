import { API_URL } from "../lib/api";
import { useEffect, useState } from "react";

interface ZoneData {
  zone: string;
  attempts: number;
  made: number;
  points: number;
  fg_pct: number;
}

interface ShotZoneResponse {
  player_id: number;
  zones: ZoneData[];
}

const API_BASE = API_URL;

// ── Heat-map: azul (frio) → amarelo (médio) → vermelho (quente) ───────────
function heatColor(fgPct: number): string {
  if (fgPct < 0.30) return "#1e3a8a";   // azul escuro
  if (fgPct < 0.38) return "#3b82f6";   // azul
  if (fgPct < 0.45) return "#f59e0b";   // amarelo
  if (fgPct < 0.53) return "#f97316";   // laranja
  return "#dc2626";                      // vermelho
}

const EMPTY = "#1e293b";

const LEGEND = [
  { label: "53%+",    color: "#dc2626" },
  { label: "45–53%",  color: "#f97316" },
  { label: "38–45%",  color: "#f59e0b" },
  { label: "30–38%",  color: "#3b82f6" },
  { label: "<30%",    color: "#1e3a8a" },
];

// ── Zonas renderizadas de trás para a frente ──────────────────────────────
// Left/Right Above Break 3 = metades esquerda/direita do fundo completo.
// Mid-Range pinta por cima (cobre interior do arco dos 3pt).
// Paint pinta por cima do Mid-Range. RA pinta por cima do Paint.
const ZONE_ORDER = [
  "Left Above Break 3",
  "Right Above Break 3",
  "Left Corner 3",
  "Right Corner 3",
  "Mid-Range",
  "In The Paint (Non-RA)",
  "Restricted Area",
];

function ZoneShape({ name, fill, stroke = "#0f172a", strokeWidth = 2 }: {
  name: string; fill: string; stroke?: string; strokeWidth?: number;
}) {
  const s = { fill, stroke, strokeWidth } as React.CSSProperties;
  const noStroke = { fill, stroke: "none" } as React.CSSProperties;
  switch (name) {
    case "Left Above Break 3":
      return <rect x={0} y={0} width={250} height={470} style={noStroke} />;
    case "Right Above Break 3":
      return <rect x={250} y={0} width={250} height={470} style={noStroke} />;
    case "Left Corner 3":
      return <rect x={0} y={330} width={30} height={140} style={s} />;
    case "Right Corner 3":
      return <rect x={470} y={330} width={30} height={140} style={s} />;
    case "Mid-Range":
      return <path d="M 30,470 L 30,330 A 237.5,237.5 0 0 1 470,330 L 470,470 Z" style={s} />;
    case "In The Paint (Non-RA)":
      return <rect x={170} y={268} width={160} height={202} style={s} />;
    case "Restricted Area":
      return <circle cx={250} cy={418} r={40} style={s} />;
    default:
      return null;
  }
}

// Posição do label dentro de cada zona
const LABEL: Record<string, { x: number; y: number; rotate?: number; small?: boolean }> = {
  "Restricted Area":        { x: 250, y: 440 },
  "In The Paint (Non-RA)":  { x: 250, y: 350 },
  "Left Corner 3":          { x: 15,  y: 395, rotate: -90, small: true },
  "Right Corner 3":         { x: 485, y: 395, rotate: -90, small: true },
  "Mid-Range":              { x: 250, y: 228 },
  "Left Above Break 3":     { x: 105, y: 165 },
  "Right Above Break 3":    { x: 395, y: 165 },
};

export function ShotZoneChart({ playerId }: { playerId: number }) {
  const [data, setData] = useState<ShotZoneResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [hovered, setHovered] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(false);
    setData(null);
    let cancelled = false;

    async function load(retries = 3) {
      for (let i = 0; i < retries; i++) {
        if (cancelled) return;
        try {
          const r = await fetch(`${API_BASE}/stats/player/${playerId}/shot-zones`);
          if (!r.ok) {
            if (r.status === 503 && i < retries - 1) {
              await new Promise((res) => setTimeout(res, 6000 + i * 6000));
              continue;
            }
            throw new Error(`${r.status}`);
          }
          const d: ShotZoneResponse = await r.json();
          if (!cancelled) { setData(d); setLoading(false); }
          return;
        } catch {
          if (cancelled) return;
          if (i < retries - 1) await new Promise((res) => setTimeout(res, 6000 + i * 6000));
        }
      }
      if (!cancelled) { setError(true); setLoading(false); }
    }

    load();
    return () => { cancelled = true; };
  }, [playerId]);

  const zoneMap: Record<string, ZoneData> = {};
  for (const z of data?.zones ?? []) zoneMap[z.zone] = z;
  const hovZ = hovered ? zoneMap[hovered] : null;

  return (
    <div className="bg-gray-900 rounded-xl p-4 border border-gray-800 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="text-white font-semibold text-sm">Shot Zones</h3>
        <span className="text-gray-500 text-xs">2025-26</span>
      </div>

      {loading && (
        <div className="flex items-center justify-center h-40 text-gray-500 text-sm">
          A carregar...
        </div>
      )}
      {error && (
        <div className="flex items-center justify-center h-40 text-gray-500 text-sm">
          Dados indisponíveis
        </div>
      )}

      {!loading && !error && data && (
        <>
          {/* Hover info */}
          <div className="min-h-[28px] flex items-center justify-center">
            {hovZ ? (
              <div className="flex items-center gap-3 text-xs">
                <span className="text-gray-300 font-medium">{hovZ.zone}</span>
                <span className="font-bold" style={{ color: heatColor(hovZ.fg_pct) }}>
                  {(hovZ.fg_pct * 100).toFixed(1)}%
                </span>
                <span className="text-gray-500">{hovZ.made}/{hovZ.attempts} · {hovZ.points} pts</span>
              </div>
            ) : (
              <span className="text-gray-600 text-xs">Passe o rato por uma zona</span>
            )}
          </div>

          {/* Court */}
          <div>
            <svg
              viewBox="0 120 500 350"
              style={{ width: "80%", display: "block", margin: "0 auto", background: "#0f172a", borderRadius: 8 }}
              onMouseLeave={() => setHovered(null)}
            >
              {/* Zone fills */}
              {ZONE_ORDER.map((name) => {
                const z = zoneMap[name];
                const fill = z && z.attempts > 0 ? heatColor(z.fg_pct) : EMPTY;
                const lp = LABEL[name];
                const isHov = hovered === name;

                return (
                  <g key={name} onMouseEnter={() => setHovered(name)}>
                    <ZoneShape name={name} fill={fill} />
                    {isHov && (
                      <ZoneShape
                        name={name}
                        fill="rgba(255,255,255,0.22)"
                        stroke="white"
                        strokeWidth={2}
                      />
                    )}

                    {/* FG% label */}
                    {lp && z && z.attempts > 0 && (
                      <text
                        x={lp.x} y={lp.y}
                        textAnchor="middle"
                        dominantBaseline="middle"
                        fontSize={lp.small ? 13 : 16}
                        fontWeight="700"
                        fill="#fff"
                        stroke="#000"
                        strokeWidth={2.5}
                        paintOrder="stroke"
                        transform={lp.rotate ? `rotate(${lp.rotate},${lp.x},${lp.y})` : undefined}
                        style={{ pointerEvents: "none" }}
                      >
                        {(z.fg_pct * 100).toFixed(0)}%
                      </text>
                    )}

                  </g>
                );
              })}

              {/* Court lines */}
              <rect x={0} y={120} width={500} height={350} fill="none" stroke="#334155" strokeWidth={2} />
              <rect x={170} y={268} width={160} height={202} fill="none" stroke="#475569" strokeWidth={1.5} />
              <path d="M 190,268 A 60,60 0 0 0 310,268" fill="none" stroke="#475569" strokeWidth={1.5} strokeDasharray="6 5" />
              <path d="M 190,268 A 60,60 0 0 1 310,268" fill="none" stroke="#475569" strokeWidth={1.5} />
              <path d="M 30,470 L 30,330 A 237.5,237.5 0 0 1 470,330 L 470,470" fill="none" stroke="#64748b" strokeWidth={2} />
              <circle cx={250} cy={418} r={40} fill="none" stroke="#475569" strokeWidth={1.5} />
              <line x1={222} y1={428} x2={278} y2={428} stroke="#94a3b8" strokeWidth={3} />
              <circle cx={250} cy={418} r={10} fill="none" stroke="#94a3b8" strokeWidth={2.5} />
            </svg>
          </div>

          {/* Zone table */}
          {(data.zones ?? []).some((z) => z.attempts > 0) && (
            <table className="w-full text-xs text-gray-300">
              <thead>
                <tr className="text-gray-500 border-b border-gray-800">
                  <th className="text-left py-1 font-normal">Zona</th>
                  <th className="text-right py-1 font-normal">FG%</th>
                  <th className="text-right py-1 font-normal">Tent.</th>
                  <th className="text-right py-1 font-normal">Pts</th>
                </tr>
              </thead>
              <tbody>
                {[...data.zones]
                  .filter((z) => z.attempts > 0)
                  .sort((a, b) => b.points - a.points)
                  .map((z) => (
                    <tr
                      key={z.zone}
                      className="border-b border-gray-800/50 hover:bg-gray-800/40"
                      onMouseEnter={() => setHovered(z.zone)}
                      onMouseLeave={() => setHovered(null)}
                    >
                      <td className="py-1 flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full inline-block shrink-0"
                          style={{ background: z.attempts > 0 ? heatColor(z.fg_pct) : EMPTY }} />
                        {z.zone}
                      </td>
                      <td className="text-right">{(z.fg_pct * 100).toFixed(1)}%</td>
                      <td className="text-right">{z.attempts}</td>
                      <td className="text-right font-semibold text-white">{z.points}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </div>
  );
}
