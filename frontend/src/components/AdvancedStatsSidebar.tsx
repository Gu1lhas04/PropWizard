import { FiActivity, FiTarget } from "react-icons/fi";

interface TrackingStats {
    potential_ast?: number;
    ast?: number;
    ast_conversion_rate?: number;
    reb_chances?: number;
    reb?: number;
    reb_conversion_rate?: number;
    adj_reb_chance_pct?: number;
}

interface AdvancedStatsSidebarProps {
    statKey: string;
    trackingStats?: TrackingStats;
    logs: any[];
}

export function AdvancedStatsSidebar({
    statKey,
    trackingStats,
    logs,
}: AdvancedStatsSidebarProps) {

    const getAverage = (key: string) => {
        if (!logs || logs.length === 0) return 0;
        const validLogs = logs.filter(l => l[key] !== undefined && l[key] !== null);
        if (validLogs.length === 0) return 0;
        const sum = validLogs.reduce((acc, curr) => acc + (curr[key] as number), 0);
        return sum / validLogs.length;
    };

    const avgFGA = getAverage('fga');
    const avgFG3A = getAverage('fg3a');
    const avgFGM = getAverage('fgm');
    const avgFG3M = getAverage('fg3m');

    const renderTrackingBar = (label: string, actual: number, potential: number, colorClass: string) => {
        const percentage = potential > 0 ? (actual / potential) * 100 : 0;

        return (
            <div className="mb-5">
                <div className="flex justify-between text-sm font-semibold mb-2" style={{ color: "var(--pw-text)" }}>
                    <span>{label}</span>
                    <span>{actual.toFixed(1)} <span style={{ color: "var(--pw-text-muted)" }} className="font-normal">/ {potential.toFixed(1)}</span></span>
                </div>
                <div
                    className="h-6 rounded-full overflow-hidden relative border"
                    style={{ backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)" }}
                >
                    <div className={`absolute top-0 left-0 h-full ${colorClass} opacity-15 w-full`}></div>
                    <div
                        className={`absolute top-0 left-0 h-full ${colorClass}`}
                        style={{ width: `${percentage}%` }}
                    ></div>
                </div>
                <div className="flex justify-between mt-1">
                    <span className="text-[10px] font-medium tracking-wide uppercase" style={{ color: "var(--pw-text-muted)" }}>Efficiency</span>
                    <span className="text-xs font-bold" style={{ color: "var(--pw-text-secondary)" }}>{percentage.toFixed(0)}%</span>
                </div>
            </div>
        );
    };

    return (
        <div
            className="rounded-xl border overflow-hidden min-h-[260px] flex flex-col"
            style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
        >
            {/* Header */}
            <div
                className="p-4 flex justify-between items-center"
                style={{ backgroundColor: "var(--pw-surface-alt)", borderBottom: "1px solid var(--pw-border)" }}
            >
                <h3 className="font-bold flex items-center gap-2" style={{ color: "var(--pw-text)" }}>
                    <FiActivity style={{ color: "var(--pw-purple-text)" }} /> Advanced Stats
                </h3>
                <span
                    className="text-xs font-semibold px-2 py-1 rounded"
                    style={{ backgroundColor: "var(--pw-surface)", color: "var(--pw-text-muted)" }}
                >
                    2025-26 Season
                </span>
            </div>

            <div className="p-5 flex-1 flex flex-col gap-6 justify-center">
                <div>
                    <p className="text-xs font-bold uppercase mb-4 flex items-center gap-2 tracking-wider" style={{ color: "var(--pw-text-muted)" }}>
                        <FiTarget /> Tracking Data (Avg)
                    </p>

                    {(statKey === 'ast' || statKey === 'pts_ast') && trackingStats?.potential_ast !== undefined && (
                        renderTrackingBar("Potential Assists", trackingStats.ast || 0, trackingStats.potential_ast, "bg-blue-500")
                    )}

                    {(statKey === 'reb' || statKey === 'pts_reb') && trackingStats?.reb_chances !== undefined && (
                        renderTrackingBar("Rebound Chances", trackingStats.reb || 0, trackingStats.reb_chances, "bg-orange-500")
                    )}

                    {(statKey === 'pts' || statKey === 'pts_reb' || statKey === 'pts_ast') && avgFGA > 0 && (
                        renderTrackingBar("Field Goals (Vol)", avgFGM, avgFGA, "bg-emerald-500")
                    )}

                    {(statKey === 'fg3m') && avgFG3A > 0 && (
                        renderTrackingBar("3-Point Shots", avgFG3M, avgFG3A, "bg-indigo-500")
                    )}

                    {statKey !== 'ast' && statKey !== 'reb' && statKey !== 'pts_ast' && statKey !== 'pts_reb' && statKey !== 'fg3m' && statKey !== 'pts' && (
                        <div className="text-sm italic text-center py-8" style={{ color: "var(--pw-text-muted)" }}>
                            Selecione uma estatistica principal para ver dados de tracking.
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
