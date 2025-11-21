import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { FiX, FiAlertCircle } from "react-icons/fi";
import { Link } from "react-router-dom";

interface Player {
    name: string;
    position: string | null;
    status: "confirmed" | "out" | "questionable" | "doubtful" | "probable";
    is_starter: boolean;
    image_url?: string | null;
    play_percentage?: number;
    is_expected_lineup?: boolean;
    player_id?: number;
}

interface GameDetailsModalProps {
    gameId: number;
    awayTeam: string;
    homeTeam: string;
    isOpen: boolean;
    onClose: () => void;
}

const GameDetailsModal: React.FC<GameDetailsModalProps> = ({
    gameId,
    awayTeam,
    homeTeam,
    isOpen,
    onClose,
}) => {
    const [loading, setLoading] = useState(true);
    const [lineupsData, setLineupsData] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (isOpen && gameId) {
            fetchLineups();
        }
    }, [isOpen, gameId]);

    const fetchLineups = async () => {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch(`http://localhost:8082/games/${gameId}/lineups`);
            if (response.ok) {
                const data = await response.json();
                setLineupsData(data.lineups);
            } else {
                setError("Não foi possível carregar as informações do jogo.");
            }
        } catch (err) {
            setError("Erro ao conectar ao servidor.");
        } finally {
            setLoading(false);
        }
    };



    const renderPlayerList = (players: Player[]) => {
        // Group players:
        // - Expected Lineup: First 5 players from Rotowire's "Expected Lineup" section
        // - Other categories: Players NOT in expected lineup, grouped by percentage
        const expectedLineup = players.filter((p) => p.is_expected_lineup === true);
        const probable = players.filter((p) => p.play_percentage === 75 && p.is_expected_lineup !== true);
        const questionable = players.filter((p) => p.play_percentage === 50 && p.is_expected_lineup !== true);
        const doubtful = players.filter((p) => p.play_percentage === 25 && p.is_expected_lineup !== true);
        const out = players.filter((p) => (p.play_percentage === 0 || p.status === "out") && p.is_expected_lineup !== true);

        // Helper function to get player headshot URL with fallback
        const getPlayerImage = (player: Player) => {
            if (player.image_url) {
                return player.image_url;
            }
            // Fallback to UI Avatars if no image
            return `https://ui-avatars.com/api/?name=${encodeURIComponent(player.name)}&background=random&size=64&bold=true`;
        };

        const renderPlayerCard = (player: Player, idx: number, forceCategory?: 'confirmed' | 'probable' | 'questionable' | 'doubtful' | 'out') => {
            // Determine category based on play_percentage if not forced
            let category = forceCategory;
            if (!category) {
                if (player.play_percentage === 0 || player.status === "out") {
                    category = 'out';
                } else if (player.play_percentage === 25) {
                    category = 'doubtful';
                } else if (player.play_percentage === 50) {
                    category = 'questionable';
                } else if (player.play_percentage === 75) {
                    category = 'probable';
                } else {
                    category = 'confirmed';
                }
            }

            const config = {
                confirmed: { bg: 'bg-white', border: 'border-gray-200', textColor: 'text-green-600', opacity: '' },
                probable: { bg: 'bg-blue-50', border: 'border-blue-200', textColor: 'text-blue-600', opacity: '' },
                questionable: { bg: 'bg-yellow-50', border: 'border-yellow-200', textColor: 'text-yellow-600', opacity: '' },
                doubtful: { bg: 'bg-orange-50', border: 'border-orange-200', textColor: 'text-orange-600', opacity: '' },
                out: { bg: 'bg-red-50', border: 'border-red-200', textColor: 'text-red-600', opacity: 'opacity-60 grayscale' }
            };

            const style = config[category];

            const cardContent = (
                <div
                    className={`flex items-center gap-3 p-3 rounded-lg border ${style.border} ${style.bg} hover:shadow-sm transition-shadow cursor-pointer`}
                >
                    {/* Player Image */}
                    <img
                        src={getPlayerImage(player)}
                        alt={player.name}
                        className={`w-14 h-14 rounded-full object-cover border-2 border-gray-100 ${style.opacity}`}
                        onError={(e) => {
                            // Fallback if image fails to load
                            e.currentTarget.src = `https://ui-avatars.com/api/?name=${encodeURIComponent(player.name)}&background=random&size=64&bold=true`;
                        }}
                    />

                    {/* Player Info */}
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                            <h4 className="font-semibold text-gray-900 truncate">{player.name}</h4>
                            {player.is_starter && (
                                <span className="text-[10px] font-bold bg-gray-900 text-white px-1.5 py-0.5 rounded uppercase tracking-wider">
                                    Starter
                                </span>
                            )}
                        </div>
                        <div className="flex items-center gap-2 text-sm text-gray-500">
                            <span>{player.position || 'N/A'}</span>
                            <span>•</span>
                            <span className={`font-medium capitalize ${style.textColor}`}>
                                {player.status} {player.play_percentage !== undefined && `(${player.play_percentage}%)`}
                            </span>
                        </div>
                    </div>
                </div>
            );

            if (player.player_id) {
                return (
                    <Link to={`/player/${player.player_id}`} key={idx} className="block mb-2">
                        {cardContent}
                    </Link>
                );
            }

            return (
                <div key={idx} className="mb-2">
                    {cardContent}
                </div>
            );
        };

        return (
            <div className="space-y-5">
                {/* Expected Lineup - Players from Rotowire's Expected Lineup section */}
                {expectedLineup.length > 0 && (
                    <div>
                        <h4 className="text-sm font-bold text-gray-700 mb-3 uppercase tracking-wide flex items-center gap-2">
                            <span className="w-2 h-2 bg-green-500 rounded-full"></span>
                            Titulares Esperados
                        </h4>
                        <div className="space-y-2">
                            {expectedLineup.map((player, idx) => renderPlayerCard(player, idx))}
                        </div>
                    </div>
                )}

                {/* Probable (75%) */}
                {probable.length > 0 && (
                    <div>
                        <h4 className="text-sm font-bold text-gray-700 mb-3 uppercase tracking-wide flex items-center gap-2">
                            <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                            Provável (75%)
                        </h4>
                        <div className="space-y-2">
                            {probable.map((player, idx) => renderPlayerCard(player, idx, 'probable'))}
                        </div>
                    </div>
                )}

                {/* Questionable (50%) */}
                {questionable.length > 0 && (
                    <div>
                        <h4 className="text-sm font-bold text-gray-700 mb-3 uppercase tracking-wide flex items-center gap-2">
                            <span className="w-2 h-2 bg-yellow-500 rounded-full"></span>
                            Em Dúvida (50%)
                        </h4>
                        <div className="space-y-2">
                            {questionable.map((player, idx) => renderPlayerCard(player, idx, 'questionable'))}
                        </div>
                    </div>
                )}

                {/* Doubtful (25%) */}
                {doubtful.length > 0 && (
                    <div>
                        <h4 className="text-sm font-bold text-gray-700 mb-3 uppercase tracking-wide flex items-center gap-2">
                            <span className="w-2 h-2 bg-orange-500 rounded-full"></span>
                            Duvidoso (25%)
                        </h4>
                        <div className="space-y-2">
                            {doubtful.map((player, idx) => renderPlayerCard(player, idx, 'doubtful'))}
                        </div>
                    </div>
                )}

                {/* Out (0%) */}
                {out.length > 0 && (
                    <div>
                        <h4 className="text-sm font-bold text-gray-700 mb-3 uppercase tracking-wide flex items-center gap-2">
                            <span className="w-2 h-2 bg-red-500 rounded-full"></span>
                            Fora (0%)
                        </h4>
                        <div className="space-y-2">
                            {out.map((player, idx) => renderPlayerCard(player, idx, 'out'))}
                        </div>
                    </div>
                )}

                {/* No players found */}
                {expectedLineup.length === 0 && probable.length === 0 && questionable.length === 0 && doubtful.length === 0 && out.length === 0 && (
                    <p className="text-sm text-gray-400 italic text-center py-4">
                        Nenhuma informação de lineup disponível
                    </p>
                )}
            </div>
        );
    };

    if (!isOpen) return null;

    return (
        <AnimatePresence>
            {isOpen && (
                <>
                    {/* Backdrop */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onClose}
                        className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"
                    >
                        {/* Modal */}
                        <motion.div
                            initial={{ scale: 0.9, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            exit={{ scale: 0.9, opacity: 0 }}
                            onClick={(e) => e.stopPropagation()}
                            className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden"
                        >
                            {/* Header */}
                            <div className="bg-gradient-to-r from-blue-600 to-purple-600 p-6 text-white">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <h2 className="text-2xl font-bold">Detalhes do Jogo</h2>
                                        <p className="text-blue-100 mt-1">
                                            {awayTeam} vs {homeTeam}
                                        </p>
                                    </div>
                                    <div className="flex items-center gap-4">
                                        <Link
                                            to={`/game/${gameId}`}
                                            className="px-4 py-2 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 transition-colors"
                                        >
                                            Ver Jogo em Direto
                                        </Link>
                                        <button
                                            onClick={onClose}
                                            className="p-2 hover:bg-gray-100 rounded-full transition-colors"
                                        >
                                            <FiX size={24} className="text-gray-500" />
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Content */}
                            <div className="p-6 overflow-y-auto max-h-[calc(90vh-120px)]">
                                {loading ? (
                                    <div className="flex flex-col items-center justify-center py-12">
                                        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500 mb-4"></div>
                                        <p className="text-gray-500">Carregando informações...</p>
                                    </div>
                                ) : error ? (
                                    <div className="flex flex-col items-center justify-center py-12">
                                        <FiAlertCircle className="text-red-500 mb-4" size={48} />
                                        <p className="text-gray-700 font-medium">{error}</p>
                                        <button
                                            onClick={fetchLineups}
                                            className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                                        >
                                            Tentar novamente
                                        </button>
                                    </div>
                                ) : lineupsData ? (
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                        {/* Away Team */}
                                        <div className="bg-gray-50 p-4 rounded-xl">
                                            <h3 className="text-xl font-bold text-gray-800 mb-4 pb-2 border-b-2 border-blue-500">
                                                {lineupsData.away_team || awayTeam}
                                            </h3>
                                            {renderPlayerList(lineupsData.away_players || [])}
                                        </div>

                                        {/* Home Team */}
                                        <div className="bg-gray-50 p-4 rounded-xl">
                                            <h3 className="text-xl font-bold text-gray-800 mb-4 pb-2 border-b-2 border-purple-500">
                                                {lineupsData.home_team || homeTeam}
                                            </h3>
                                            {renderPlayerList(lineupsData.home_players || [])}
                                        </div>
                                    </div>
                                ) : (
                                    <div className="text-center py-12">
                                        <p className="text-gray-500">Nenhuma informação disponível.</p>
                                    </div>
                                )}
                            </div>
                        </motion.div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
};

export default GameDetailsModal;
