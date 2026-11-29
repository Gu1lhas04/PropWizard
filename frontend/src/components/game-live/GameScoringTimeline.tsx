import React from "react";
import type { PlayByPlayAction } from "../../api/types";
import { formatGameTime } from "./formatGameTime";

const GameScoringTimeline: React.FC<{
    plays: PlayByPlayAction[];
    homeTeamId: number;
}> = ({ plays, homeTeamId }) => {
    // Filter and sort plays
    const scoringPlays = plays
        .filter(p =>
            (p.isFieldGoal && p.shotResult === "Made") ||
            (p.actionType === "freethrow" && (p.shotResult === "Made" || p.shotResult === "Make" || (!p.description?.toUpperCase().includes("MISS") && !p.shotResult)))
        )
        .sort((a, b) => {
            if (b.period !== a.period) return b.period - a.period;
            return b.actionNumber - a.actionNumber;
        });

    // Group by quarter
    const playsByQuarter = scoringPlays.reduce((acc, play) => {
        const period = play.period;
        if (!acc[period]) acc[period] = [];
        acc[period].push(play);
        return acc;
    }, {} as Record<number, PlayByPlayAction[]>);

    const quarters = Object.keys(playsByQuarter).map(Number).sort((a, b) => b - a);

    // State for expanded quarters (default to latest quarter only)
    const [expandedQuarters, setExpandedQuarters] = React.useState<Record<number, boolean>>({});

    // Último quarto aberto por defeito; os outros conforme o utilizador abriu/fechou
    const isExpanded = (q: number) => expandedQuarters[q] ?? q === quarters[0];

    const toggleQuarter = (q: number) => {
        setExpandedQuarters(prev => ({
            ...prev,
            [q]: !(prev[q] ?? q === quarters[0])
        }));
    };

    return (
        <div className="max-h-[600px] overflow-y-auto px-4 py-2">
            {scoringPlays.length > 0 ? (
                <div className="relative">
                    {/* Vertical Line (Background) */}
                    <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gray-200 -translate-x-1/2 z-0"></div>

                    <div className="space-y-6 py-4 relative z-10">
                        {quarters.map((quarter) => (
                            <div key={quarter} className="mb-2">
                                {/* Quarter Header */}
                                <div
                                    onClick={() => toggleQuarter(quarter)}
                                    className="flex items-center justify-center py-4 cursor-pointer hover:opacity-80 transition-opacity"
                                >
                                    <div className="bg-gray-900 text-white text-sm font-bold px-4 py-1.5 rounded-full border border-gray-800 z-20 flex items-center gap-2 shadow-sm">
                                        <span>Q{quarter}</span>
                                        <span className="text-gray-400 text-xs font-normal">
                                            {playsByQuarter[quarter][0].scoreAway} - {playsByQuarter[quarter][0].scoreHome}
                                        </span>
                                        <span className={`transform transition-transform duration-200 ${isExpanded(quarter) ? 'rotate-180' : ''}`}>
                                            ▼
                                        </span>
                                    </div>
                                </div>

                                {/* Plays for this quarter */}
                                {isExpanded(quarter) && (
                                    <div className="space-y-8 mt-4">
                                        {playsByQuarter[quarter].map((play, idx) => {
                                            const is3Pointer = play.actionType === "3pt" || play.subType?.includes("3pt");
                                            const isFreeThrow = play.actionType === "freethrow" || play.actionType?.toLowerCase().includes("free");
                                            const points = is3Pointer ? 3 : (isFreeThrow ? 1 : 2);
                                            const isHomeTeam = play.teamId === homeTeamId;
                                            const playerImg = `https://cdn.nba.com/headshots/nba/latest/260x190/${play.personId}.png`;

                                            return (
                                                <div key={`${quarter}-${idx}`} className={`flex items-center w-full ${isHomeTeam ? 'flex-row-reverse' : 'flex-row'}`}>
                                                    {/* Content Card */}
                                                    <div className={`w-[calc(50%-30px)] flex ${isHomeTeam ? 'justify-start' : 'justify-end'}`}>
                                                        <div className={`flex items-center gap-4 p-4 rounded-2xl shadow-sm border transition-all hover:shadow-md bg-white max-w-lg w-full ${isHomeTeam ? 'border-blue-100 hover:border-blue-300 flex-row-reverse text-right' : 'border-gray-200 hover:border-gray-400 text-left'
                                                            }`}>
                                                            {/* Player Info */}
                                                            <div className="flex-1 min-w-0">
                                                                <div className="font-bold text-gray-900 truncate text-base">
                                                                    {play.playerName || play.playerNameI}
                                                                </div>
                                                                <div className="text-sm text-gray-500 truncate mt-1 font-medium">
                                                                    {is3Pointer ? '3-Point Shot' : (isFreeThrow ? 'Free Throw' : '2-Point Shot')}
                                                                </div>
                                                                {play.assistPersonId && (
                                                                    <div className={`text-xs text-blue-600 mt-1 font-medium flex items-center gap-1 ${isHomeTeam ? 'justify-end' : 'justify-start'}`}>
                                                                        <span className="opacity-75">Assist:</span>
                                                                        <span>{play.assistPlayerNameInitial}</span>
                                                                    </div>
                                                                )}
                                                                <div className="text-xs text-gray-400 mt-2 font-mono">
                                                                    {play.scoreAway} - {play.scoreHome}
                                                                </div>
                                                            </div>

                                                            {/* Points Badge */}
                                                            <div className={`flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center font-black text-white text-sm shadow-md ${is3Pointer ? 'bg-purple-600' : (isFreeThrow ? 'bg-green-600' : 'bg-blue-600')
                                                                }`}>
                                                                +{points}
                                                            </div>

                                                            {/* Player Image */}
                                                            <div className="relative">
                                                                <img
                                                                    src={playerImg}
                                                                    alt={play.playerName}
                                                                    className="w-14 h-14 rounded-full object-cover border-2 border-white shadow-md bg-gray-50"
                                                                    onError={e => {
                                                                        (e.target as HTMLImageElement).src = 'https://via.placeholder.com/56?text=' + (play.playerName?.charAt(0) || '?');
                                                                    }}
                                                                />
                                                                <div className={`absolute -bottom-1 -right-1 w-5 h-5 rounded-full border-2 border-white flex items-center justify-center text-[10px] font-bold text-white ${isHomeTeam ? 'bg-blue-600' : 'bg-gray-500'
                                                                    }`}>
                                                                    {play.teamTricode?.charAt(0)}
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    {/* Center Time Marker */}
                                                    <div className="w-[60px] flex justify-center items-center">
                                                        <div className="px-3 py-1 bg-white rounded-full border border-gray-200 shadow-sm flex items-center justify-center text-xs font-bold text-gray-600 z-20">
                                                            {formatGameTime(play.clock, play.period).split(' ')[1]}
                                                        </div>
                                                    </div>

                                                    {/* Empty Space for alignment */}
                                                    <div className="w-[calc(50%-30px)]"></div>
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                </div>
            ) : (
                <div className="text-center py-16 text-gray-400">
                    <div className="text-5xl mb-4 opacity-20">📊</div>
                    <div className="font-semibold text-lg">No scoring plays yet</div>
                    <p className="text-sm mt-2 opacity-60">Plays will appear here as the game progresses</p>
                </div>
            )
            }
        </div >
    );
};

export default GameScoringTimeline;
