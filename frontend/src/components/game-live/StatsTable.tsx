import React from "react";
import type { BoxscorePlayer as PlayerStats } from "../../api/types";

const StatsTable: React.FC<{ teamName: string; players: PlayerStats[]; onPlayerClick: (player: PlayerStats) => void }> = ({ teamName, players, onPlayerClick }) => {
    return (
        <div className="rounded-xl shadow-sm overflow-hidden" style={{ backgroundColor: "var(--pw-surface)", border: "1px solid var(--pw-border)" }}>
            <div className="px-4 py-3" style={{ borderBottom: "1px solid var(--pw-border)", backgroundColor: "var(--pw-surface-alt)" }}>
                <h3 className="font-bold text-sm" style={{ color: "var(--pw-text)" }}>{teamName} Stats</h3>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full text-xs text-left whitespace-nowrap">
                    <thead className="text-xs uppercase" style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)", borderBottom: "1px solid var(--pw-border)" }}>
                        <tr>
                            <th className="px-3 py-2 font-medium sticky left-0 z-10" style={{ backgroundColor: "var(--pw-surface-alt)" }}>Player</th>
                            <th className="px-2 py-2 font-medium text-center">MIN</th>
                            <th className="px-2 py-2 font-medium text-center">PTS</th>
                            <th className="px-2 py-2 font-medium text-center">REB</th>
                            <th className="px-2 py-2 font-medium text-center">AST</th>
                        </tr>
                    </thead>
                    <tbody>
                        {players.map((player) => {
                            if (!player.played) {
                                return (
                                    <tr key={player.personId} className="transition-colors" style={{ color: "var(--pw-text-muted)" }}>
                                        <td className="px-3 py-2 font-medium sticky left-0 z-10" style={{ backgroundColor: "var(--pw-surface)" }}>
                                            <div className="flex items-center gap-2">
                                                <img
                                                    src={`https://cdn.nba.com/headshots/nba/latest/260x190/${player.personId}.png`}
                                                    alt={player.name}
                                                    className="w-6 h-6 rounded-full object-cover grayscale opacity-50"
                                                    style={{ backgroundColor: "var(--pw-surface-alt)" }}
                                                    onError={(e) => {
                                                        (e.target as HTMLImageElement).src = 'https://via.placeholder.com/24?text=' + player.name.charAt(0);
                                                    }}
                                                />
                                                <div className="flex flex-col">
                                                    <span className="text-xs" style={{ color: "var(--pw-text-muted)" }}>{player.name}</span>
                                                    <span className="text-[9px]" style={{ color: "var(--pw-text-muted)", opacity: 0.6 }}>{player.notPlayingDescription || player.notPlayingReason || "DNP"}</span>
                                                </div>
                                            </div>
                                        </td>
                                        <td colSpan={4} className="px-3 py-2"></td>
                                    </tr>
                                );
                            }
                            return (
                                <tr
                                    key={player.personId}
                                    className="transition-colors cursor-pointer border-l-4"
                                    style={{
                                        backgroundColor: player.oncourt ? "var(--pw-green-soft)" : "transparent",
                                        borderLeftColor: player.oncourt ? "var(--pw-success)" : "transparent",
                                    }}
                                    onMouseEnter={(e) => e.currentTarget.style.backgroundColor = player.oncourt ? "var(--pw-green-soft)" : "var(--pw-hover)"}
                                    onMouseLeave={(e) => e.currentTarget.style.backgroundColor = player.oncourt ? "var(--pw-green-soft)" : "transparent"}
                                    onClick={() => onPlayerClick(player)}
                                >
                                    <td className="px-3 py-2 font-medium sticky left-0 z-10" style={{ backgroundColor: player.oncourt ? "var(--pw-green-soft)" : "var(--pw-surface)", color: "var(--pw-text)" }}>
                                        <div className="flex items-center gap-2">
                                            <div className="relative">
                                                <img
                                                    src={`https://cdn.nba.com/headshots/nba/latest/260x190/${player.personId}.png`}
                                                    alt={player.name}
                                                    className="w-12 h-12 rounded-full object-cover"
                                                    style={{ backgroundColor: "var(--pw-surface-alt)", boxShadow: player.oncourt ? "0 0 0 2px var(--pw-success)" : "none" }}
                                                    onError={(e) => {
                                                        (e.target as HTMLImageElement).src = 'https://via.placeholder.com/32?text=' + player.name.charAt(0);
                                                    }}
                                                />
                                                {player.oncourt && (
                                                    <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full animate-pulse" style={{ backgroundColor: "var(--pw-success)", border: "2px solid var(--pw-surface)" }}></span>
                                                )}
                                            </div>
                                            <div className="flex flex-col">
                                                <div className="flex items-center gap-1.5">
                                                    <span className="font-semibold text-sm" style={{ color: player.oncourt ? "var(--pw-success-text)" : "var(--pw-text)" }}>{player.name}</span>
                                                    {player.starter && (
                                                        <span className="text-[9px] px-1.5 py-0.5 rounded font-bold tracking-wider" style={{ backgroundColor: "var(--pw-text)", color: "var(--pw-bg)" }}>
                                                            STARTER
                                                        </span>
                                                    )}
                                                </div>
                                                <div className="flex items-center gap-1.5 text-[10px]" style={{ color: "var(--pw-text-muted)" }}>
                                                    <span>#{player.jerseyNum}</span>
                                                    <span>•</span>
                                                    <span>{player.position}</span>
                                                </div>
                                            </div>
                                        </div>
                                    </td>
                                    <td className="px-2 py-2 text-center font-mono text-xs" style={{ color: "var(--pw-text-secondary)" }}>{player.minutes}</td>
                                    <td className="px-2 py-2 text-center font-bold text-sm" style={{ color: "var(--pw-text)" }}>{player.points}</td>
                                    <td className="px-2 py-2 text-center text-xs" style={{ color: "var(--pw-text-secondary)" }}>{player.rebounds}</td>
                                    <td className="px-2 py-2 text-center text-xs" style={{ color: "var(--pw-text-secondary)" }}>{player.assists}</td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
        </div>
    );
};


export default StatsTable;
