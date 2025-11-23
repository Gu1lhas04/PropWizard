import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { format, addDays } from "date-fns";
import GameDetailsModal from "@/components/GameDetailsModal";
import { DateNavigator } from "@/components/games/DateNavigator";
import { GamesGrid } from "@/components/games/GamesGrid";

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

const GamesPage: React.FC = () => {
    const navigate = useNavigate();
    const [games, setGames] = useState<Game[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchParams] = useSearchParams();
    const [selectedDate, setSelectedDate] = useState<Date>(() => {
        const dateParam = searchParams.get("date");
        return dateParam ? new Date(dateParam) : new Date();
    });
    const [selectedGame, setSelectedGame] = useState<Game | null>(null);
    const [isModalOpen, setIsModalOpen] = useState(false);

    useEffect(() => {
        fetchGames(selectedDate);
    }, [selectedDate]);

    const fetchGames = async (targetDate: Date) => {
        setLoading(true);
        try {
            // Check if targetDate is today
            const today = new Date();
            const isToday = targetDate.getDate() === today.getDate() &&
                targetDate.getMonth() === today.getMonth() &&
                targetDate.getFullYear() === today.getFullYear();

            const prevDay = addDays(targetDate, -1);
            const nextDay = addDays(targetDate, 1);

            const dates = [prevDay, targetDate, nextDay];
            const allGames: Game[] = [];

            for (const d of dates) {
                const dateStr = format(d, "yyyy-MM-dd");

                // If this date is TODAY, use the live scoreboard endpoint
                const isDateToday = d.getDate() === today.getDate() &&
                    d.getMonth() === today.getMonth() &&
                    d.getFullYear() === today.getFullYear();

                if (isDateToday) {
                    try {
                        const response = await fetch(`http://localhost:8082/live-scoreboard`);
                        if (response.ok) {
                            const data = await response.json();
                            // data.games is the array
                            if (data.games) {
                                allGames.push(...data.games);
                            }
                        }
                    } catch (e) {
                        console.error("Error fetching live scoreboard:", e);
                    }
                } else {
                    // Otherwise use the regular database endpoint
                    const response = await fetch(`http://localhost:8082/games/?date_str=${dateStr}`);
                    if (response.ok) {
                        const data = await response.json();
                        allGames.push(...data);
                    }
                }
            }

            // Deduplicate games by nba_game_id just in case
            const uniqueGames = Array.from(new Map(allGames.map(g => [g.nba_game_id, g])).values());

            // Filter games to only include those that start on the selected calendar day in local time
            const filteredGames = uniqueGames.filter(game => {
                // Parse the game start time in local timezone
                if (game.status.includes("ET") || game.status.includes("PM") || game.status.includes("AM")) {
                    try {
                        const datePart = game.game_date.split('T')[0];
                        const timePart = game.status.replace(" ET", "");
                        const gameStartLocal = new Date(`${datePart} ${timePart} EST`);

                        // Check if this game starts on the selected calendar day (local time)
                        const gameDay = format(gameStartLocal, "yyyy-MM-dd");
                        const selectedDay = format(targetDate, "yyyy-MM-dd");

                        return gameDay === selectedDay;
                    } catch (e) {
                        // If parsing fails, include the game
                        return true;
                    }
                }
                // For live/finished games, use the game_date as-is
                const gameDate = format(new Date(game.game_date), "yyyy-MM-dd");
                const selectedDay = format(targetDate, "yyyy-MM-dd");
                return gameDate === selectedDay;
            });

            setGames(filteredGames);
        } catch (error) {
            console.error("Error fetching games:", error);
            setGames([]);
        } finally {
            setLoading(false);
        }
    };

    const dateInputRef = React.useRef<HTMLInputElement>(null);

    const handlePrevDay = () => setSelectedDate((prev) => addDays(prev, -1));
    const handleNextDay = () => setSelectedDate((prev) => addDays(prev, 1));

    const handleDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.value) {
            setSelectedDate(new Date(e.target.value));
        }
    };

    const handleGameDetailsClick = (game: Game) => {
        // Check if game is future (has ET/PM/AM in status)
        const hasScheduledTime = game.status.includes("ET") || game.status.includes("PM") || game.status.includes("AM");

        if (hasScheduledTime) {
            // Parse the game start time and check if it's in the future
            try {
                const datePart = game.game_date.split('T')[0];
                const timePart = game.status.replace(" ET", "");
                const gameStartTime = new Date(`${datePart} ${timePart} EST`);
                const now = new Date();

                // If game start time is in the future, show modal
                // Otherwise, navigate to live page (game has started or finished)
                if (gameStartTime > now) {
                    setSelectedGame(game);
                    setIsModalOpen(true);
                } else {
                    navigate(`/game/${game.id}`);
                }
            } catch (e) {
                // If parsing fails, assume it's a future game and show modal
                setSelectedGame(game);
                setIsModalOpen(true);
            }
        } else {
            // Game is live or finished (status shows "Live", "Final", etc.)
            navigate(`/game/${game.id}`);
        }
    };

    const handleCloseModal = () => {
        setIsModalOpen(false);
        setSelectedGame(null);
    };

    return (
        <div className="p-8 bg-gradient-to-br from-gray-50 to-blue-50 min-h-screen">
            <DateNavigator
                selectedDate={selectedDate}
                onPrevDay={handlePrevDay}
                onNextDay={handleNextDay}
                onDateChange={handleDateChange}
                dateInputRef={dateInputRef}
            />

            <GamesGrid
                games={games}
                loading={loading}
                onGameClick={handleGameDetailsClick}
            />

            {/* Game Details Modal */}
            {selectedGame && (
                <GameDetailsModal
                    gameId={selectedGame.id}
                    awayTeam={selectedGame.visitor_team}
                    homeTeam={selectedGame.home_team}
                    isOpen={isModalOpen}
                    onClose={handleCloseModal}
                />
            )}
        </div>
    );
};

export default GamesPage;
