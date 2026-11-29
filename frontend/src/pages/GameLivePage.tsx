import React, { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useBoxscore, usePlayByPlay, useShots } from "../api/queries";
import type { BoxscorePlayer as PlayerStats } from "../api/types";
import { useParams } from "react-router-dom";
import { FiRefreshCw } from "react-icons/fi";
import BackButton from "@/components/BackButton";
import GameScoringTimeline from "@/components/game-live/GameScoringTimeline";
import PlayerDrawer from "@/components/game-live/PlayerDrawer";
import StatsTable from "@/components/game-live/StatsTable";
import { formatGameTime } from "@/components/game-live/formatGameTime";






const LIVE_REFRESH_MS = 30_000;

const GameLivePage: React.FC = () => {
    const { id } = useParams<{ id: string }>();
    const [selectedPlayer, setSelectedPlayer] = useState<PlayerStats | null>(null);
    const [activeTab, setActiveTab] = useState<'stats' | 'timeline'>('stats');

    // Boxscore, lançamentos e play-by-play: refresh a cada 30s enquanto o jogo não acabar
    const qc = useQueryClient();
    const box = useBoxscore(id);
    const isFinal = (box.data?.status ?? "").toLowerCase().startsWith("final");
    const refresh = isFinal ? false : LIVE_REFRESH_MS;
    const { data: boxscore = null, isLoading: loading } = box;
    const error = box.isError && !boxscore;
    const { data: shots = [], isLoading: loadingShots } = useShots(id, refresh);
    const { data: playByPlay = [] } = usePlayByPlay(id, refresh);

    const handlePlayerClick = (player: PlayerStats) => {
        setSelectedPlayer(player);
    };

    const closeDrawer = () => {
        setSelectedPlayer(null);
    };

    if (loading && !boxscore) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: "var(--pw-bg)" }}>
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            </div>
        );
    }

    if (error) {
        return <BackButton />;
    }

    if (!boxscore) return null;

    const { home_team, away_team, status, clock } = boxscore;

    // Check if game has started (has stats)
    const hasStats = home_team.players.length > 0 || away_team.players.length > 0;

    return (
        <div className="min-h-screen p-4 md:p-6 relative" style={{ backgroundColor: "var(--pw-bg)" }}>
            {/* Header */}
            <header className="mb-6">

                <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 md:p-6 mt-4">

                    <BackButton />
                    <div className="flex flex-col md:flex-row items-center justify-between gap-6">
                        {/* Visitor Team */}
                        <div className="text-center flex-1 flex flex-col items-center">
                            <img
                                src={`https://cdn.nba.com/logos/nba/${away_team.teamId}/global/L/logo.svg`}
                                alt={away_team.name}
                                className="w-16 h-16 object-contain mb-2"
                                onError={(e) => {
                                    (e.target as HTMLImageElement).style.display = 'none';
                                }}
                            />
                            <h2 className="text-lg md:text-xl font-bold text-gray-900 mb-1">{away_team.name}</h2>
                            <div className="text-4xl md:text-5xl font-black text-gray-900">
                                {away_team.score}
                            </div>
                        </div>

                        {/* Game Info */}
                        <div className="flex flex-col items-center gap-2">
                            <div className="px-3 py-1 bg-gray-100 rounded-full text-xs font-semibold text-gray-600 uppercase">
                                {status} {clock && `• ${clock.startsWith('PT') ? formatGameTime(clock, 0).split(' ')[1] : clock}`}
                            </div>
                            <button
                                onClick={() => {
                                    qc.invalidateQueries({ queryKey: ["game", String(id)] });
                                }}
                                className="p-2 text-gray-400 hover:text-blue-600 transition-colors"
                                title="Refresh Stats"
                            >
                                <FiRefreshCw size={18} />
                            </button>
                        </div>

                        {/* Home Team */}
                        <div className="text-center flex-1 flex flex-col items-center">
                            <img
                                src={`https://cdn.nba.com/logos/nba/${home_team.teamId}/global/L/logo.svg`}
                                alt={home_team.name}
                                className="w-16 h-16 object-contain mb-2"
                                onError={(e) => {
                                    (e.target as HTMLImageElement).style.display = 'none';
                                }}
                            />
                            <h2 className="text-lg md:text-xl font-bold text-gray-900 mb-1">{home_team.name}</h2>
                            <div className="text-4xl md:text-5xl font-black text-gray-900">
                                {home_team.score}
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            {/* Tabs and Content */}
            {hasStats ? (
                <>
                    {/* Tab Headers */}
                    <div className="bg-white rounded-xl border-2 border-gray-200 shadow-sm overflow-hidden mb-6">
                        <div className="flex border-b-2 border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100">
                            <button
                                onClick={() => setActiveTab('stats')}
                                className={`flex-1 px-6 py-4 text-sm font-black uppercase tracking-wide transition-all ${activeTab === 'stats'
                                    ? 'bg-white text-blue-600 border-b-4 border-blue-600'
                                    : 'text-gray-600 hover:text-gray-900'
                                    }`}
                            >
                                Team Stats
                            </button>
                            <button
                                onClick={() => setActiveTab('timeline')}
                                className={`flex-1 px-6 py-4 text-sm font-black uppercase tracking-wide transition-all ${activeTab === 'timeline'
                                    ? 'bg-white text-blue-600 border-b-4 border-blue-600'
                                    : 'text-gray-600 hover:text-gray-900'
                                    }`}
                            >
                                Game Timeline
                            </button>
                        </div>
                    </div>

                    {/* Tab Content */}
                    {activeTab === 'stats' ? (
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
                            {/* Away Team Table */}
                            <StatsTable teamName={away_team.name} players={away_team.players} onPlayerClick={handlePlayerClick} />

                            {/* Home Team Table */}
                            <StatsTable teamName={home_team.name} players={home_team.players} onPlayerClick={handlePlayerClick} />
                        </div>
                    ) : (
                        <div className="bg-white rounded-xl border-2 border-gray-200 shadow-sm overflow-hidden">
                            <div className="px-4 py-3 border-b-2 border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100">
                                <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">Complete Game Timeline</h3>
                            </div>
                            <div className="p-4">
                                {playByPlay.length > 0 ? (
                                    <GameScoringTimeline plays={playByPlay} homeTeamId={home_team.teamId} />
                                ) : (
                                    <div className="text-center py-12 text-gray-400">
                                        <div className="text-4xl mb-3">📊</div>
                                        <div className="font-semibold">No timeline data available</div>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </>
            ) : (
                <div className="flex flex-col items-center justify-center py-16 bg-white rounded-xl border border-gray-100 text-center">
                    <div className="bg-gray-50 p-4 rounded-full mb-4">
                        <FiRefreshCw className="text-gray-400" size={28} />
                    </div>
                    <h3 className="text-lg font-bold text-gray-900 mb-2">Game Has Not Started</h3>
                    <p className="text-gray-500 max-w-md text-sm">
                        Live stats will appear here once the game begins.
                        Current status: <span className="font-semibold text-gray-700">{status}</span>
                    </p>
                </div>
            )}

            {/* Side Panel Drawer */}
            {selectedPlayer && (
                <PlayerDrawer
                    player={selectedPlayer}
                    allShots={shots}
                    allPlayByPlay={playByPlay}
                    onClose={closeDrawer}
                    loadingShots={loadingShots}
                />
            )}
        </div>
    );
};

export default GameLivePage;
