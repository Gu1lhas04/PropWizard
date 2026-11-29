import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { FiRefreshCw, FiX } from "react-icons/fi";
import BackButton from "@/components/BackButton";

interface PlayerStats {
    personId: number;
    name: string;
    jerseyNum: string;
    position: string;
    starter: boolean;
    oncourt: boolean;
    played: boolean;
    status: string;
    notPlayingReason: string;
    notPlayingDescription: string;
    minutes: string;
    points: number;
    rebounds: number;
    reboundsOffensive: number;
    reboundsDefensive: number;
    assists: number;
    steals: number;
    blocks: number;
    turnovers: number;
    fouls: number;
    fgM: number;
    fgA: number;
    fgPct: number;
    fg3M: number;
    fg3A: number;
    fg3Pct: number;
    ftM: number;
    ftA: number;
    ftPct: number;
}

interface TeamData {
    teamId: number;
    name: string;
    score: number;
    players: PlayerStats[];
}

interface GameBoxscore {
    game_id: number;
    nba_game_id: string;
    status: string;
    period: number;
    clock: string;
    home_team: TeamData;
    away_team: TeamData;
}

interface Shot {
    personId: number;
    playerName: string;
    teamId: number;
    x: number;
    y: number;
    shotResult: string;
    actionType: string;
    subType: string;
    period: number;
    clock: string;
    description: string;
}

interface PlayByPlayAction {
    actionNumber: number;
    period: number;
    clock: string;
    timeActual: string;
    teamId: number;
    teamTricode: string;
    personId: number;
    playerName: string;
    playerNameI: string;
    actionType: string;
    subType: string;
    descriptor: string;
    description: string;
    scoreHome: string;
    scoreAway: string;
    isFieldGoal?: boolean;
    shotResult?: string;
    pointsTotal?: number;
    assistPersonId?: number;
    assistPlayerNameInitial?: string;
    assistTotal?: number;
    isRebound?: boolean;
    reboundTotal?: number;
    reboundDefensiveTotal?: number;
    reboundOffensiveTotal?: number;
    isSteal?: boolean;
    stealPersonId?: number;
    isBlock?: boolean;
    blockPersonId?: number;
    isTurnover?: boolean;
    turnoverTotal?: number;
}

const formatGameTime = (clock: string, period: number) => {
    const match = clock?.match(/PT(\d+)M(\d+(?:\.\d+)?)S/);
    if (!match) return `Q${period} ${clock}`;

    const minutes = match[1];
    const seconds = Math.floor(parseFloat(match[2])).toString().padStart(2, '0');

    return `Q${period} ${minutes}:${seconds}`;
};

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

    React.useEffect(() => {
        if (quarters.length > 0) {
            setExpandedQuarters(prev => ({
                ...prev,
                [quarters[0]]: true
            }));
        }
    }, [quarters.length]); // Only run when new quarters appear

    const toggleQuarter = (q: number) => {
        setExpandedQuarters(prev => ({
            ...prev,
            [q]: !prev[q]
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
                                        <span className={`transform transition-transform duration-200 ${expandedQuarters[quarter] ? 'rotate-180' : ''}`}>
                                            ▼
                                        </span>
                                    </div>
                                </div>

                                {/* Plays for this quarter */}
                                {expandedQuarters[quarter] && (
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
const GameLivePage: React.FC = () => {
    const { id } = useParams<{ id: string }>();
    const [boxscore, setBoxscore] = useState<GameBoxscore | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedPlayer, setSelectedPlayer] = useState<PlayerStats | null>(null);
    const [shots, setShots] = useState<Shot[]>([]);
    const [loadingShots, setLoadingShots] = useState(false);
    const [playByPlay, setPlayByPlay] = useState<PlayByPlayAction[]>([]);
    const [_loadingPlayByPlay, setLoadingPlayByPlay] = useState(false);
    const [activeTab, setActiveTab] = useState<'stats' | 'timeline'>('stats');

    const fetchBoxscore = async () => {
        setLoading(true);
        try {
            const response = await fetch(`${API_URL}/games/${id}/boxscore`);
            if (!response.ok) {
                throw new Error("Failed to fetch boxscore");
            }
            const data = await response.json();
            setBoxscore(data);
            setError(null);
        } catch (err) {
            console.error(err);
            setError("Failed to load game data. Please try again later.");
        } finally {
            setLoading(false);
        }
    };

    const fetchShots = async () => {
        if (!id) return;
        setLoadingShots(true);
        try {
            const response = await fetch(`${API_URL}/games/${id}/shots`);
            if (!response.ok) {
                throw new Error("Failed to fetch shots");
            }
            const data = await response.json();
            setShots(data);
        } catch (err) {
            console.error("Error fetching shots:", err);
        } finally {
            setLoadingShots(false);
        }
    };

    const fetchPlayByPlay = async () => {
        if (!id) return;
        setLoadingPlayByPlay(true);
        try {
            const response = await fetch(`${API_URL}/games/${id}/playbyplay`);
            if (!response.ok) {
                throw new Error("Failed to fetch play-by-play data");
            }
            const data = await response.json();
            setPlayByPlay(data.plays || []); // Extract plays array from response
        } catch (err) {
            console.error("Error fetching play-by-play:", err);
            setPlayByPlay([]); // Set empty array on error
        } finally {
            setLoadingPlayByPlay(false);
        }
    };

    useEffect(() => {
        if (id) {
            fetchBoxscore();
            fetchShots();
            fetchPlayByPlay();
            // Auto-refresh every 30 seconds
            const interval = setInterval(() => {
                fetchBoxscore();
                fetchShots();
                fetchPlayByPlay();
            }, 30000);
            return () => clearInterval(interval);
        }
    }, [id]);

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
                                    fetchBoxscore();
                                    fetchShots();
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


const ShotChart: React.FC<{ shots: Shot[] }> = ({ shots }) => {
    return (
        <div className="bg-white rounded-lg">
            <div className="relative w-full" style={{ paddingBottom: '94%' }}>
                {/* Basketball court background image */}
                <img
                    src="/basketball-court.png"
                    alt="Basketball Court"
                    className="absolute inset-0 w-full h-full object-cover"
                />

                {/* SVG overlay for shots */}
                <svg
                    viewBox="0 0 500 470"
                    className="absolute inset-0 w-full h-full"
                    preserveAspectRatio="xMidYMid meet"
                >
                    {/* Shots */}
                    {shots.map((shot, idx) => {
                        // NBA API coordinates:
                        // x: 0-100 (0 = basket, 100 = opposite basket)
                        // y: 0-100 (0 = left sideline, 50 = center, 100 = right sideline)

                        let x = shot.x;
                        let y = shot.y;

                        // If shot is from far half (x > 50), mirror to our half
                        if (x > 50) {
                            x = 100 - x;  // Mirror X (distance from basket)
                            y = 100 - y;  // Mirror Y (left-right flip)
                        }

                        // Invert Y so left becomes right and vice versa
                        y = 100 - y;

                        // Map coordinates to SVG (half court):
                        // x (0-50) -> vertical (10-460) - distance from basket
                        // y (0-100) -> horizontal (25-475) - left to right
                        const svgX = 25 + (y * 450 / 100);  // Y API -> X SVG (horizontal)
                        const svgY = 10 + (x * 2 * 450 / 100);  // X API -> Y SVG (vertical, scaled for half court)

                        const isMade = shot.shotResult === "Made";

                        return (
                            <g key={idx}>
                                <circle
                                    cx={svgX}
                                    cy={svgY}
                                    r="8"
                                    fill={isMade ? "#10b981" : "#ef4444"}
                                    opacity="0.9"
                                    stroke="white"
                                    strokeWidth="2.5"
                                    className="hover:opacity-100 transition-opacity cursor-pointer"
                                >
                                    <title>{shot.description}</title>
                                </circle>
                            </g>
                        );
                    })}
                </svg>
            </div>
            <div className="flex items-center justify-center gap-6 mt-3 text-xs pb-2">
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded-full bg-green-500 border border-white"></div>
                    <span className="font-medium text-gray-700">Made ({shots.filter(s => s.shotResult === "Made").length})</span>
                </div>
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded-full bg-red-500 border border-white"></div>
                    <span className="font-medium text-gray-700">Missed ({shots.filter(s => s.shotResult === "Missed").length})</span>
                </div>
            </div>
        </div>
    );
};

export default GameLivePage;
