import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";

interface PropOutcome {
    bookmaker: string;
    label: string; // Over/Under
    point: number;
    price: number;
    last_updated: string;
}

interface PropsData {
    player_name: string;
    team: string;
    props: Record<string, PropOutcome[]>;
}

interface PlayerPropsProps {
    playerId: number;
}

const MARKET_LABELS: Record<string, string> = {
    player_points: "Pontos",
    player_rebounds: "Rebotes",
    player_assists: "Assistências",
    player_points_rebounds_assists: "PTS + REB + AST",
    player_points_assists: "PTS + AST",
    player_points_rebounds: "PTS + REB",
    player_rebounds_assists: "REB + AST",
    player_blocks: "Bloqueios",
    player_steals: "Roubos",
    player_threes: "Bolas de 3",
};

export const PlayerProps: React.FC<PlayerPropsProps> = ({ playerId }) => {
    const [data, setData] = useState<PropsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchProps = async (force = false) => {
        setLoading(true);
        try {
            const url = `http://localhost:8082/props/player/${playerId}${force ? "?force_refresh=true" : ""}`;
            const res = await fetch(url);
            if (!res.ok) throw new Error("Falha ao buscar props");
            const json = await res.json();
            setData(json);
        } catch (err) {
            console.error(err);
            setError("Não foi possível carregar as odds no momento.");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchProps();
    }, [playerId]);

    if (loading) return <div className="p-4 text-center text-gray-500 animate-pulse">Carregando odds...</div>;

    // Se não tiver dados e não estiver carregando, mostra mensagem mas com botão de refresh
    if (error || !data || Object.keys(data.props).length === 0) {
        return (
            <div className="p-6 bg-gray-50 rounded-xl border border-gray-100 text-center">
                <p className="text-gray-500 mb-4">Nenhuma aposta disponível para este jogador no momento.</p>
                <button
                    onClick={() => fetchProps(true)}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
                >
                    Atualizar Odds
                </button>
            </div>
        );
    }

    // Função para formatar odd americana (-110, +150)
    const formatPrice = (price: number) => {
        return price > 0 ? `+${price}` : `${price}`;
    };

    return (
        <div className="mt-8">
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
                    🎯 Betting Props <span className="text-sm font-normal text-gray-500 bg-gray-100 px-2 py-1 rounded-md">The Odds API</span>
                </h2>
                <button
                    onClick={() => fetchProps(true)}
                    className="flex items-center gap-2 px-3 py-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors text-sm font-medium"
                    title="Forçar atualização da API (Gasta créditos)"
                >
                    🔄 Atualizar
                </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {Object.entries(data.props).map(([marketKey, outcomes]) => {
                    const label = MARKET_LABELS[marketKey] || marketKey.replace("player_", "").replace(/_/g, " ");

                    // Agrupar por bookmaker ou mostrar o melhor?
                    // Vamos mostrar apenas o primeiro bookmaker encontrado para simplificar, ou listar todos.
                    // Para simplificar a UI, vamos pegar o primeiro outcome (geralmente Over) de cada bookmaker único
                    // Mas a estrutura salva é uma lista plana. Vamos pegar o outcome 'Over' mais comum ou o primeiro.

                    const overOutcome = outcomes.find(o => o.label === "Over");
                    const underOutcome = outcomes.find(o => o.label === "Under");

                    if (!overOutcome && !underOutcome) return null;

                    return (
                        <motion.div
                            key={marketKey}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm hover:shadow-md transition-shadow"
                        >
                            <h3 className="text-lg font-bold text-gray-800 mb-3 border-b pb-2">{label}</h3>

                            <div className="space-y-3">
                                {overOutcome && (
                                    <div className="flex justify-between items-center">
                                        <span className="text-sm font-medium text-gray-600">Over {overOutcome.point}</span>
                                        <span className="text-sm font-bold text-blue-600 bg-blue-50 px-2 py-1 rounded">
                                            {formatPrice(overOutcome.price)}
                                        </span>
                                    </div>
                                )}

                                {underOutcome && (
                                    <div className="flex justify-between items-center">
                                        <span className="text-sm font-medium text-gray-600">Under {underOutcome.point}</span>
                                        <span className="text-sm font-bold text-red-600 bg-red-50 px-2 py-1 rounded">
                                            {formatPrice(underOutcome.price)}
                                        </span>
                                    </div>
                                )}

                                <div className="text-xs text-gray-400 text-right mt-2">
                                    {overOutcome?.bookmaker || underOutcome?.bookmaker}
                                </div>
                            </div>
                        </motion.div>
                    );
                })}
            </div>
        </div>
    );
};
