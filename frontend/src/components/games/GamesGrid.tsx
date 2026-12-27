import React from "react";
import { GameRow } from "./GameRow";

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

interface GamesGridProps {
    games: Game[];
    loading: boolean;
    onGameClick: (game: Game) => void;
}

export const GamesGrid: React.FC<GamesGridProps> = ({ games, loading, onGameClick }) => {
    if (loading) {
        return (
            <div className="flex justify-center items-center h-64">
                <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2" style={{ borderColor: "var(--pw-accent)" }}></div>
            </div>
        );
    }

    if (games.length === 0) {
        return (
            <div className="flex flex-col items-center justify-center h-64 rounded-2xl border-dashed" style={{ backgroundColor: "var(--pw-surface)", border: "2px dashed var(--pw-border)" }}>
                <p className="text-lg" style={{ color: "var(--pw-text-muted)" }}>Não há jogos agendados para este dia.</p>
            </div>
        );
    }

    return (
        // uma linha por jogo (antes eram cartões grandes e só cabiam 1–2 por ecrã)
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-1.5 md:gap-2">
            {games.map((game) => (
                <GameRow key={game.id} game={game} onClick={onGameClick} />
            ))}
        </div>
    );
};
