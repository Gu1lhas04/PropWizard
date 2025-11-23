import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";

interface SafeBet {
    player_id: number;
    player_name: string;
    player_image: string | null;
    team_name: string;
    team_image: string | null;
    stat_type: string;
    stat_label: string;
    line: number;
    hit_rate: number;
    hits: number;
    total_games: number;
    player_avg: number;
    over_odds: number | null;
    under_odds: number | null;
}

export default function SafeBetsPage() {
    const [safeBets, setSafeBets] = useState<SafeBet[]>([]);
    const [loading, setLoading] = useState(true);
    const [minHitRate, setMinHitRate] = useState(0.8);
    const [selectedStat, setSelectedStat] = useState<string>("all");
    const navigate = useNavigate();

    useEffect(() => {
        fetchSafeBets();
    }, [minHitRate]);

    const fetchSafeBets = async () => {
        setLoading(true);
        try {
            const res = await fetch(
                `http://localhost:8082/safe-bets?min_hit_rate=${minHitRate}&lookback_games=10&min_games=5`
            );
            if (!res.ok) throw new Error();
            const data = await res.json();
            setSafeBets(data);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    const convertToDecimal = (americanOdds: number | null): string => {
        if (!americanOdds) return "-";
        if (americanOdds > 0) {
            return (1 + americanOdds / 100).toFixed(2);
        } else {
            return (1 + 100 / Math.abs(americanOdds)).toFixed(2);
        }
    };

    const filteredBets = selectedStat === "all"
        ? safeBets
        : safeBets.filter(bet => bet.stat_label === selectedStat);

    const statTypes = Array.from(new Set(safeBets.map(bet => bet.stat_label)));

    return (
        <div className="p-6 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900 mb-2">
                    🎯 Apostas Seguras
                </h1>
                <p className="text-gray-600">
                    Jogadores com alta taxa de acerto nas suas prop lines
                </p>
            </div>

            {/* Filters */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Hit Rate Filter */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Taxa Mínima de Acerto: {(minHitRate * 100).toFixed(0)}%
                        </label>
                        <input
                            type="range"
                            min="0.5"
                            max="1"
                            step="0.05"
                            value={minHitRate}
                            onChange={(e) => setMinHitRate(parseFloat(e.target.value))}
                            className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                        />
                        <div className="flex justify-between text-xs text-gray-500 mt-1">
                            <span>50%</span>
                            <span>100%</span>
                        </div>
                    </div>

                    {/* Stat Type Filter */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Filtrar por Estatística
                        </label>
                        <select
                            value={selectedStat}
                            onChange={(e) => setSelectedStat(e.target.value)}
                            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        >
                            <option value="all">Todas</option>
                            {statTypes.map(stat => (
                                <option key={stat} value={stat}>{stat}</option>
                            ))}
                        </select>
                    </div>
                </div>

                <button
                    onClick={fetchSafeBets}
                    className="mt-4 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
                >
                    Atualizar Resultados
                </button>
            </div>

            {/* Loading State */}
            {loading && (
                <div className="text-center py-12">
                    <p className="text-gray-500">A carregar apostas seguras...</p>
                </div>
            )}

            {/* Results Count */}
            {!loading && (
                <div className="mb-4">
                    <p className="text-sm text-gray-600">
                        {filteredBets.length} aposta{filteredBets.length !== 1 ? "s" : ""} encontrada{filteredBets.length !== 1 ? "s" : ""}
                    </p>
                </div>
            )}

            {/* Safe Bets Grid */}
            {!loading && filteredBets.length === 0 && (
                <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
                    <p className="text-gray-500">
                        Nenhuma aposta segura encontrada com estes critérios.
                    </p>
                    <p className="text-sm text-gray-400 mt-2">
                        Tenta reduzir a taxa mínima de acerto.
                    </p>
                </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredBets.map((bet, index) => (
                    <div
                        key={`${bet.player_id}-${bet.stat_type}-${index}`}
                        onClick={() => navigate(`/player/${bet.player_id}`)}
                        className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow cursor-pointer"
                    >
                        {/* Player Header */}
                        <div className="flex items-center gap-4 mb-4">
                            <img
                                src={bet.player_image || "https://via.placeholder.com/60"}
                                alt={bet.player_name}
                                className="w-16 h-16 rounded-full object-cover"
                            />
                            <div className="flex-1">
                                <h3 className="font-bold text-gray-900">{bet.player_name}</h3>
                                <div className="flex items-center gap-2 text-sm text-gray-600">
                                    {bet.team_image && (
                                        <img src={bet.team_image} alt={bet.team_name} className="w-4 h-4" />
                                    )}
                                    <span>{bet.team_name}</span>
                                </div>
                            </div>
                        </div>

                        {/* Stat Badge */}
                        <div className="inline-block px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium mb-4">
                            {bet.stat_label}
                        </div>

                        {/* Hit Rate */}
                        <div className="mb-4">
                            <div className="flex justify-between items-center mb-2">
                                <span className="text-sm font-medium text-gray-700">Taxa de Acerto</span>
                                <span className="text-lg font-bold text-green-600">
                                    {(bet.hit_rate * 100).toFixed(0)}%
                                </span>
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2">
                                <div
                                    className="bg-green-500 h-2 rounded-full transition-all"
                                    style={{ width: `${bet.hit_rate * 100}%` }}
                                ></div>
                            </div>
                            <p className="text-xs text-gray-500 mt-1">
                                {bet.hits}/{bet.total_games} jogos
                            </p>
                        </div>

                        {/* Stats Grid */}
                        <div className="grid grid-cols-2 gap-4 mb-4">
                            <div>
                                <p className="text-xs text-gray-500 uppercase tracking-wider">Line</p>
                                <p className="text-xl font-bold text-gray-900">{bet.line}</p>
                            </div>
                            <div>
                                <p className="text-xs text-gray-500 uppercase tracking-wider">Média</p>
                                <p className="text-xl font-bold text-gray-900">{bet.player_avg}</p>
                            </div>
                        </div>

                        {/* Odds */}
                        <div className="border-t border-gray-200 pt-4">
                            <div className="flex justify-between items-center">
                                <div>
                                    <p className="text-xs text-gray-500 uppercase tracking-wider">Over</p>
                                    <p className="text-lg font-bold text-green-600">
                                        {convertToDecimal(bet.over_odds)}
                                    </p>
                                </div>
                                <div className="text-right">
                                    <p className="text-xs text-gray-500 uppercase tracking-wider">Under</p>
                                    <p className="text-lg font-bold text-red-600">
                                        {convertToDecimal(bet.under_odds)}
                                    </p>
                                </div>
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
