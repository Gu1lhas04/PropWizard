import React from "react";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/card";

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
    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
        >
            <Card
                onClick={() => onClick(game)}
                className={`overflow-hidden bg-white border border-gray-100 shadow-sm hover:shadow-md transition-all duration-300 group cursor-pointer ${compact ? 'text-sm' : ''}`}
            >
                {/* Teams Matchup */}
                <div className={compact ? "p-3" : "p-6"}>
                    <div className="flex justify-between items-center">
                        {/* Visitor Team */}
                        <div className="flex flex-col items-center flex-1">
                            <div className={`relative mb-2 p-2 bg-gray-50 rounded-full border border-gray-100 group-hover:scale-105 transition-transform duration-300 ${compact ? 'w-12 h-12' : 'w-20 h-20 mb-4'}`}>
                                {game.visitor_team_image ? (
                                    <img
                                        src={game.visitor_team_image}
                                        alt={game.visitor_team}
                                        className="w-full h-full object-contain"
                                    />
                                ) : (
                                    <div className="w-full h-full bg-gray-200 rounded-full flex items-center justify-center text-xs text-gray-400">
                                        N/A
                                    </div>
                                )}
                            </div>
                            <span className={`text-center font-bold text-gray-800 leading-tight ${compact ? 'text-xs' : 'text-sm'}`}>
                                {game.visitor_team}
                            </span>
                            {game.visitor_score !== null && (
                                <span className={`font-bold mt-1 text-gray-900 ${compact ? 'text-lg' : 'text-2xl'}`}>{game.visitor_score}</span>
                            )}
                        </div>

                        {/* VS / Info */}
                        <div className="flex flex-col items-center justify-center px-2">
                            <span className={`text-gray-300 font-black italic mb-2 ${compact ? 'text-sm' : 'text-xl'}`}>VS</span>
                            <div className={`px-2 py-1 rounded bg-gray-100 font-bold text-gray-500 uppercase tracking-wide ${compact ? 'text-[9px]' : 'text-[10px]'}`}>
                                {(() => {
                                    if (game.status.includes("ET") || game.status.includes("PM") || game.status.includes("AM")) {
                                        try {
                                            const datePart = game.game_date.split('T')[0];
                                            const timePart = game.status.replace(" ET", "");
                                            const dateObj = new Date(`${datePart} ${timePart} EST`);
                                            if (!isNaN(dateObj.getTime())) {
                                                return dateObj.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                                            }
                                        } catch (e) {
                                            // Fallback
                                        }
                                    }
                                    return game.status;
                                })()}
                            </div>
                        </div>

                        {/* Home Team */}
                        <div className="flex flex-col items-center flex-1">
                            <div className={`relative mb-2 p-2 bg-gray-50 rounded-full border border-gray-100 group-hover:scale-105 transition-transform duration-300 ${compact ? 'w-12 h-12' : 'w-20 h-20 mb-4'}`}>
                                {game.home_team_image ? (
                                    <img
                                        src={game.home_team_image}
                                        alt={game.home_team}
                                        className="w-full h-full object-contain"
                                    />
                                ) : (
                                    <div className="w-full h-full bg-gray-200 rounded-full flex items-center justify-center text-xs text-gray-400">
                                        N/A
                                    </div>
                                )}
                            </div>
                            <span className={`text-center font-bold text-gray-800 leading-tight ${compact ? 'text-xs' : 'text-sm'}`}>
                                {game.home_team}
                            </span>
                            {game.home_score !== null && (
                                <span className={`font-bold mt-1 text-gray-900 ${compact ? 'text-lg' : 'text-2xl'}`}>{game.home_score}</span>
                            )}
                        </div>
                    </div>
                </div>

                {!compact && (
                    <div className="bg-gray-50/80 p-3 border-t border-gray-100 flex justify-center">
                        <div className="text-sm text-gray-500 group-hover:text-blue-600 font-medium transition-colors flex items-center gap-1">
                            Ver Detalhes <span className="text-lg leading-none">&rsaquo;</span>
                        </div>
                    </div>
                )}
            </Card>
        </motion.div>
    );
};
