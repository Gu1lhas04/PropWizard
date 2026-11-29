import React from "react";
import { motion } from "framer-motion";
import BlowoutRisk from "@/components/BlowoutRisk";

interface Game {
    id: number;
    nba_game_id: string;
    game_date: string;
    status: string;
    home_team: string;
    home_team_image: string | null;
    home_score: number | null;
    visitor_team: string;
    visitor_team_image: string | null;
    visitor_score: number | null;
}

interface GameCardProps {
    game: Game;
    onClick: (game: Game) => void;
    compact?: boolean;
}

export const GameCard: React.FC<GameCardProps> = ({ game, onClick, compact = false }) => {
    const isFinal = game.status.toLowerCase().includes("final");
    const visitorWins = isFinal && game.visitor_score !== null && game.home_score !== null && game.visitor_score > game.home_score;
    const homeWins = isFinal && game.visitor_score !== null && game.home_score !== null && game.home_score > game.visitor_score;

    const formatStatus = () => {
        if (isFinal) return "Final";
        if (game.status.startsWith("SCHEDULED:")) {
            try {
                const utcTime = game.status.replace("SCHEDULED:", "");
                const dateObj = new Date(utcTime);
                if (!isNaN(dateObj.getTime())) {
                    return dateObj.toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit', hour12: false });
                }
            } catch { /* fallback */ }
        }
        if (game.status.includes("ET") || game.status.includes("PM") || game.status.includes("AM")) {
            // A BD guarda a hora de início em UTC (ex: 2026-11-29T20:30:00+00:00): usar diretamente.
            // Só jogos antigos guardados à meia-noite precisam de converter o texto "7:30 pm ET".
            const tipoff = new Date(game.game_date);
            if (!isNaN(tipoff.getTime()) && (tipoff.getUTCHours() !== 0 || tipoff.getUTCMinutes() !== 0)) {
                return tipoff.toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit', hour12: false });
            }
            try {
                const datePart = game.game_date.split('T')[0];
                const timePart = game.status.replace(" ET", "");
                const dateObj = new Date(`${datePart} ${timePart} EST`);
                if (!isNaN(dateObj.getTime())) {
                    return dateObj.toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit', hour12: false });
                }
            } catch { /* fallback */ }
        }
        return game.status;
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
        >
            <div
                onClick={() => onClick(game)}
                className={`overflow-hidden rounded-xl border transition-all duration-300 group cursor-pointer ${compact ? 'text-sm' : ''}`}
                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
            >
                {/* Teams Matchup */}
                <div className={compact ? "p-3" : "p-6"}>
                    <div className="flex justify-between items-center">
                        {/* Visitor Team */}
                        <div className="flex flex-col items-center flex-1">
                            <div
                                className={`relative mb-2 p-2 rounded-full border group-hover:scale-105 transition-transform duration-300 ${compact ? 'w-12 h-12' : 'w-20 h-20 mb-4'} ${isFinal && !visitorWins ? 'opacity-50' : ''}`}
                                style={{ backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)" }}
                            >
                                {game.visitor_team_image ? (
                                    <img
                                        src={game.visitor_team_image}
                                        alt={game.visitor_team}
                                        className="w-full h-full object-contain"
                                    />
                                ) : (
                                    <div className="w-full h-full rounded-full flex items-center justify-center text-xs" style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
                                        N/A
                                    </div>
                                )}
                            </div>
                            <span
                                className={`text-center font-bold leading-tight ${compact ? 'text-xs' : 'text-sm'}`}
                                style={{ color: isFinal && !visitorWins ? "var(--pw-text-muted)" : "var(--pw-text)" }}
                            >
                                {game.visitor_team}
                            </span>
                            {game.visitor_score !== null && (
                                <span
                                    className={`font-bold mt-1 ${compact ? 'text-lg' : 'text-2xl'}`}
                                    style={{ color: visitorWins ? "var(--pw-green-text)" : isFinal ? "var(--pw-text-muted)" : "var(--pw-text)" }}
                                >
                                    {game.visitor_score}
                                </span>
                            )}
                        </div>

                        {/* VS / Info */}
                        <div className="flex flex-col items-center justify-center px-2">
                            {!isFinal && (
                                <span className={`font-black italic mb-2 ${compact ? 'text-sm' : 'text-xl'}`} style={{ color: "var(--pw-text-muted)" }}>VS</span>
                            )}
                            <div
                                className={`px-2 py-1 rounded font-bold uppercase tracking-wide ${compact ? 'text-[9px]' : 'text-[10px]'}`}
                                style={isFinal
                                    ? { backgroundColor: "var(--pw-text)", color: "var(--pw-bg)" }
                                    : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }
                                }
                            >
                                {formatStatus()}
                            </div>
                        </div>

                        {/* Home Team */}
                        <div className="flex flex-col items-center flex-1">
                            <div
                                className={`relative mb-2 p-2 rounded-full border group-hover:scale-105 transition-transform duration-300 ${compact ? 'w-12 h-12' : 'w-20 h-20 mb-4'} ${isFinal && !homeWins ? 'opacity-50' : ''}`}
                                style={{ backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)" }}
                            >
                                {game.home_team_image ? (
                                    <img
                                        src={game.home_team_image}
                                        alt={game.home_team}
                                        className="w-full h-full object-contain"
                                    />
                                ) : (
                                    <div className="w-full h-full rounded-full flex items-center justify-center text-xs" style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
                                        N/A
                                    </div>
                                )}
                            </div>
                            <span
                                className={`text-center font-bold leading-tight ${compact ? 'text-xs' : 'text-sm'}`}
                                style={{ color: isFinal && !homeWins ? "var(--pw-text-muted)" : "var(--pw-text)" }}
                            >
                                {game.home_team}
                            </span>
                            {game.home_score !== null && (
                                <span
                                    className={`font-bold mt-1 ${compact ? 'text-lg' : 'text-2xl'}`}
                                    style={{ color: homeWins ? "var(--pw-green-text)" : isFinal ? "var(--pw-text-muted)" : "var(--pw-text)" }}
                                >
                                    {game.home_score}
                                </span>
                            )}
                        </div>
                    </div>
                </div>

                {/* Blowout Risk for upcoming games */}
                {!isFinal && !compact && game.id && (
                    <div className="px-4 pb-2">
                        <BlowoutRisk gameId={game.id} />
                    </div>
                )}

                {!compact && (
                    <div
                        className="p-3 flex justify-center"
                        style={{ backgroundColor: "var(--pw-surface-alt)", borderTop: "1px solid var(--pw-border)" }}
                    >
                        <div className="text-sm font-medium transition-colors flex items-center gap-1" style={{ color: "var(--pw-text-muted)" }}>
                            Ver Detalhes <span className="text-lg leading-none">&rsaquo;</span>
                        </div>
                    </div>
                )}
            </div>
        </motion.div>
    );
};
