import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { format, addDays } from "date-fns";
import { DateNavigator } from "@/components/games/DateNavigator";
import { GamesGrid } from "@/components/games/GamesGrid";

interface Game {
    id: number;
    nba_game_id: string;
    game_date: string;
    status: string;
    game_status_id?: number;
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

    useEffect(() => {
        fetchGames(selectedDate);
    }, [selectedDate]);

    const fetchGames = async (targetDate: Date) => {
        setLoading(true);
        try {
            // Check if targetDate is today
            const today = new Date();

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

            // Filter games to only include those on the selected day (local timezone)
            const selectedDay = format(targetDate, "yyyy-MM-dd");

            const filteredGames = uniqueGames.filter(game => {
                const gameDate = new Date(game.game_date);
                const gameDay = format(gameDate, "yyyy-MM-dd");
                return gameDay === selectedDay;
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
        navigate(`/game/${game.id}`);
    };

    return (
        <div className="p-8 min-h-screen" style={{ backgroundColor: "var(--pw-bg)" }}>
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

        </div>
    );
};

export default GamesPage;
