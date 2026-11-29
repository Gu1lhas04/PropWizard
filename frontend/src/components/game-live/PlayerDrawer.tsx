import React, { useState } from "react";
import { FiX } from "react-icons/fi";
import type { BoxscorePlayer as PlayerStats, PlayByPlayAction, Shot } from "../../api/types";
import ShotChart from "./ShotChart";

const PlayerDrawer: React.FC<{
    player: PlayerStats;
    allShots: Shot[];
    allPlayByPlay: PlayByPlayAction[];
    onClose: () => void;
    loadingShots: boolean;
}> = ({ player, allShots, allPlayByPlay, onClose, loadingShots }) => {
    const [selectedQuarter, setSelectedQuarter] = useState<number | null>(null);
    // Removed activeTab state as we only have stats now

    // Filter shots for this player
    const playerShots = allShots.filter(s => s.personId === player.personId);

    // Group shots by period
    const shotsByPeriod = playerShots.reduce((acc, shot) => {
        if (!acc[shot.period]) acc[shot.period] = [];
        acc[shot.period].push(shot);
        return acc;
    }, {} as Record<number, Shot[]>);

    const availableQuarters = Object.keys(shotsByPeriod).map(Number).sort((a, b) => a - b);

    // Filter shots by selected quarter
    const filteredShots = selectedQuarter ? shotsByPeriod[selectedQuarter] || [] : playerShots;





    // Calculate quarter-specific stats from play-by-play
    const calculateQuarterStats = () => {
        if (!selectedQuarter) {
            // Return full game stats
            return {
                points: player.points,
                rebounds: player.rebounds,
                assists: player.assists,
                steals: player.steals,
                blocks: player.blocks,
                turnovers: player.turnovers,
                fgM: player.fgM,
                fgA: player.fgA,
                fg3M: player.fg3M,
                fg3A: player.fg3A,
                ftM: player.ftM,
                ftA: player.ftA,
            };
        }

        // Filter play-by-play for this player and quarter (with safety check)
        const quarterPlays = (allPlayByPlay || []).filter(p => p.period === selectedQuarter);

        // Calculate points from scoring plays (field goals)
        const scoringPlays = quarterPlays.filter(p =>
            p.isFieldGoal && p.shotResult === "Made" && p.personId === player.personId
        );
        let points = scoringPlays.reduce((sum, p) => {
            // Determine points based on action type
            if (p.actionType === "3pt" || p.subType?.includes("3pt")) return sum + 3;
            return sum + 2;
        }, 0);

        // Add free throws to points calculation
        // Free throws are typically in actionType "freethrow" or similar
        const freeThrows = quarterPlays.filter(p =>
            (p.actionType === "freethrow" || p.actionType?.toLowerCase().includes("free")) &&
            (
                p.shotResult === "Made" ||
                p.shotResult === "Make" ||
                // Fallback: Check description if shotResult is missing/ambiguous
                (!p.description?.toUpperCase().includes("MISS") && !p.shotResult)
            ) &&
            p.personId === player.personId
        );
        points += freeThrows.length; // Each made FT is 1 point

        // Calculate FT stats
        const ftMade = freeThrows.length;
        const ftAttempted = quarterPlays.filter(p =>
            (p.actionType === "freethrow" || p.actionType?.toLowerCase().includes("free")) &&
            p.personId === player.personId
        ).length;

        // Calculate shooting stats from shots
        const quarterShots = filteredShots;
        const fgM = quarterShots.filter(s => s.shotResult === "Made").length;
        const fgA = quarterShots.length;
        const fg3M = quarterShots.filter(s => s.shotResult === "Made" && (s.actionType === "3pt" || s.subType?.includes("3pt"))).length;
        const fg3A = quarterShots.filter(s => s.actionType === "3pt" || s.subType?.includes("3pt")).length;

        // Calculate assists (plays where this player assisted)
        const assists = quarterPlays.filter(p => p.assistPersonId === player.personId).length;

        // Calculate rebounds
        const rebounds = quarterPlays.filter(p => p.isRebound && p.personId === player.personId).length;

        // Calculate steals
        const steals = quarterPlays.filter(p => p.isSteal && p.stealPersonId === player.personId).length;

        // Calculate blocks
        const blocks = quarterPlays.filter(p => p.isBlock && p.blockPersonId === player.personId).length;

        // Calculate turnovers
        const turnovers = quarterPlays.filter(p =>
            (p.isTurnover || p.actionType === "turnover" || p.actionType === "Turnover") &&
            p.personId === player.personId
        ).length;


        return {
            points,
            rebounds,
            assists,
            steals,
            blocks,
            turnovers,
            fgM,
            fgA,
            fg3M,
            fg3A,
            ftM: ftMade,
            ftA: ftAttempted,
        };
    };

    const quarterStats = calculateQuarterStats();

    return (
        <>
            {/* Overlay */}
            <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40" onClick={onClose}></div>

            {/* Drawer */}
            <div className="fixed right-0 top-0 h-full w-full md:w-[600px] bg-white shadow-2xl z-50 overflow-y-auto animate-slide-in-right">
                {/* Header */}
                <div className="sticky top-0 bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 flex items-center justify-between z-10 shadow-lg">
                    <div className="flex items-center gap-3">
                        <div className="relative">
                            <img
                                src={`https://cdn.nba.com/headshots/nba/latest/260x190/${player.personId}.png`}
                                alt={player.name}
                                className="w-14 h-14 rounded-full object-cover bg-white/10 ring-4 ring-white/30"
                                onError={(e) => {
                                    (e.target as HTMLImageElement).src = 'https://via.placeholder.com/56?text=' + player.name.charAt(0);
                                }}
                            />
                            {player.oncourt && (
                                <span className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-400 border-2 border-white rounded-full animate-pulse"></span>
                            )}
                        </div>
                        <div>
                            <h2 className="text-xl font-bold">{player.name}</h2>
                            <div className="flex items-center gap-2 text-xs text-blue-100">
                                <span>#{player.jerseyNum}</span>
                                <span>•</span>
                                <span>{player.position}</span>
                                {player.oncourt && (
                                    <>
                                        <span>•</span>
                                        <span className="font-semibold text-green-300">On Court</span>
                                    </>
                                )}
                            </div>
                        </div>
                    </div>
                    <button onClick={onClose} className="p-2 hover:bg-white/20 rounded-full transition-colors">
                        <FiX size={24} />
                    </button>
                </div>

                {/* Content */}
                <div className="p-4 space-y-4">
                    {/* Quarter Filter */}
                    {availableQuarters.length > 0 && (
                        <div className="bg-gradient-to-r from-gray-50 to-gray-100 rounded-xl p-4 border border-gray-200 shadow-sm">
                            <div className="flex items-center gap-2 mb-2">
                                <span className="text-xs font-bold text-gray-700 uppercase tracking-wide">Filter All Stats</span>
                                {selectedQuarter && (
                                    <span className="text-xs text-blue-600 font-medium">• Q{selectedQuarter} only</span>
                                )}
                            </div>
                            <div className="flex items-center gap-2 flex-wrap">
                                <button
                                    onClick={() => setSelectedQuarter(null)}
                                    className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${selectedQuarter === null
                                        ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-md scale-105'
                                        : 'bg-white text-gray-700 hover:bg-gray-50 border-2 border-gray-200 hover:border-blue-300'
                                        }`}
                                >
                                    Full Game
                                </button>
                                {availableQuarters.map(q => (
                                    <button
                                        key={q}
                                        onClick={() => setSelectedQuarter(q)}
                                        className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${selectedQuarter === q
                                            ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-md scale-105'
                                            : 'bg-white text-gray-700 hover:bg-gray-50 border-2 border-gray-200 hover:border-blue-300'
                                            }`}
                                    >
                                        Q{q}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Stats Grid - Now shows filtered stats */}
                    <div className="grid grid-cols-3 gap-3">
                        <div className="bg-gradient-to-br from-blue-50 to-blue-100 p-4 rounded-xl text-center border-2 border-blue-200 shadow-sm">
                            <div className="text-3xl font-black text-blue-900">{quarterStats.points}</div>
                            <div className="text-[10px] text-blue-600 uppercase mt-1 font-bold tracking-wide">
                                Points{selectedQuarter ? ` (Q${selectedQuarter})` : ''}
                            </div>
                        </div>
                        <div className="bg-gradient-to-br from-purple-50 to-purple-100 p-4 rounded-xl text-center border-2 border-purple-200 shadow-sm">
                            <div className="text-3xl font-black text-purple-900">{quarterStats.rebounds}</div>
                            <div className="text-[10px] text-purple-600 uppercase mt-1 font-bold tracking-wide">
                                Rebounds{selectedQuarter ? ` (Q${selectedQuarter})` : ''}
                            </div>
                        </div>
                        <div className="bg-gradient-to-br from-green-50 to-green-100 p-4 rounded-xl text-center border-2 border-green-200 shadow-sm">
                            <div className="text-3xl font-black text-green-900">{quarterStats.assists}</div>
                            <div className="text-[10px] text-green-600 uppercase mt-1 font-bold tracking-wide">
                                Assists{selectedQuarter ? ` (Q${selectedQuarter})` : ''}
                            </div>
                        </div>
                    </div>

                    {/* Detailed Stats - Redesigned */}
                    <div className="bg-gradient-to-br from-gray-50 to-white rounded-xl p-4 border-2 border-gray-200 shadow-sm">
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">Shooting Stats</h3>
                            {selectedQuarter && (
                                <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full font-semibold">Q{selectedQuarter}</span>
                            )}
                        </div>
                        <div className="space-y-3">
                            {/* Field Goals */}
                            <div className="bg-white rounded-lg p-3 border border-gray-200">
                                <div className="flex items-center justify-between mb-2">
                                    <span className="text-xs font-bold text-gray-600 uppercase">Field Goals</span>
                                    <span className="text-lg font-black text-gray-900">{quarterStats.fgM}/{quarterStats.fgA}</span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                                    <div
                                        className="bg-gradient-to-r from-blue-500 to-blue-600 h-2 rounded-full transition-all duration-500"
                                        style={{ width: `${quarterStats.fgA > 0 ? (quarterStats.fgM / quarterStats.fgA * 100) : 0}%` }}
                                    ></div>
                                </div>
                                <div className="text-xs text-gray-500 mt-1 font-semibold">
                                    {quarterStats.fgA > 0 ? ((quarterStats.fgM / quarterStats.fgA) * 100).toFixed(1) : '0.0'}%
                                </div>
                            </div>

                            {/* 3-Pointers */}
                            <div className="bg-white rounded-lg p-3 border border-gray-200">
                                <div className="flex items-center justify-between mb-2">
                                    <span className="text-xs font-bold text-gray-600 uppercase">3-Pointers</span>
                                    <span className="text-lg font-black text-gray-900">{quarterStats.fg3M}/{quarterStats.fg3A}</span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                                    <div
                                        className="bg-gradient-to-r from-purple-500 to-purple-600 h-2 rounded-full transition-all duration-500"
                                        style={{ width: `${quarterStats.fg3A > 0 ? (quarterStats.fg3M / quarterStats.fg3A * 100) : 0}%` }}
                                    ></div>
                                </div>
                                <div className="text-xs text-gray-500 mt-1 font-semibold">
                                    {quarterStats.fg3A > 0 ? ((quarterStats.fg3M / quarterStats.fg3A) * 100).toFixed(1) : '0.0'}%
                                </div>
                            </div>

                            {/* Free Throws - Show for both full game and quarter */}
                            <div className="bg-white rounded-lg p-3 border border-gray-200">
                                <div className="flex items-center justify-between mb-2">
                                    <span className="text-xs font-bold text-gray-600 uppercase">Free Throws</span>
                                    <span className="text-lg font-black text-gray-900">{quarterStats.ftM}/{quarterStats.ftA}</span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                                    <div
                                        className="bg-gradient-to-r from-green-500 to-green-600 h-2 rounded-full transition-all duration-500"
                                        style={{ width: `${quarterStats.ftA > 0 ? (quarterStats.ftM / quarterStats.ftA * 100) : 0}%` }}
                                    ></div>
                                </div>
                                <div className="text-xs text-gray-500 mt-1 font-semibold">
                                    {quarterStats.ftA > 0 ? ((quarterStats.ftM / quarterStats.ftA) * 100).toFixed(1) : '0.0'}%
                                </div>
                            </div>

                        </div>


                        {/* Other Stats - Now shows filtered values */}
                        <div className="grid grid-cols-3 gap-2 mt-4 pt-4 border-t border-gray-200">
                            <div className="text-center">
                                <div className="text-2xl font-black text-orange-600">{quarterStats.steals}</div>
                                <div className="text-[9px] text-gray-600 uppercase font-bold mt-0.5">Steals</div>
                            </div>
                            <div className="text-center">
                                <div className="text-2xl font-black text-red-600">{quarterStats.blocks}</div>
                                <div className="text-[9px] text-gray-600 uppercase font-bold mt-0.5">Blocks</div>
                            </div>
                            <div className="text-center">
                                <div className="text-2xl font-black text-gray-600">{quarterStats.turnovers}</div>
                                <div className="text-[9px] text-gray-600 uppercase font-bold mt-0.5">Turnovers</div>
                            </div>
                        </div>
                    </div>

                    {/* Tabs and Content */}
                    <div className="bg-white rounded-xl border-2 border-gray-200 shadow-sm overflow-hidden">
                        {/* Header */}
                        <div className="px-4 py-3 border-b-2 border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100">
                            <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">Shot Chart</h3>
                        </div>

                        {/* Content */}
                        {loadingShots ? (
                            <div className="flex items-center justify-center py-12">
                                <div className="animate-spin rounded-full h-10 w-10 border-b-3 border-blue-600"></div>
                            </div>
                        ) : filteredShots.length > 0 ? (
                            <div className="p-4">
                                <ShotChart shots={filteredShots} />
                            </div>
                        ) : (
                            <div className="text-center py-12 text-gray-400">
                                <div className="text-4xl mb-3">🏀</div>
                                <div className="font-semibold">No shots recorded{selectedQuarter ? ` in Q${selectedQuarter}` : ''}</div>
                            </div>
                        )}
                    </div>
                </div>
            </div >
        </>
    );
};



export default PlayerDrawer;
