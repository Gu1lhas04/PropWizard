import { API_URL } from "../lib/api";
import React, { useEffect, useRef, useState } from "react";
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

/** Parse "YYYY-MM-DD" as a local date (avoids UTC off-by-one in UTC+ timezones). */
function parseLocalDate(dateStr: string): Date {
    const [year, month, day] = dateStr.split("-").map(Number);
    return new Date(year, month - 1, day);
}

const GamesPage: React.FC = () => {
    const navigate = useNavigate();
    const [games, setGames] = useState<Game[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchParams] = useSearchParams();

    // Derive selectedDate directly from URL — no separate state needed
    const dateParam = searchParams.get("date");
    const selectedDate = dateParam ? parseLocalDate(dateParam) : new Date();

    const setSelectedDate = (date: Date) => {
        navigate(`/games?date=${format(date, "yyyy-MM-dd")}`, { replace: true });
    };

    useEffect(() => {
        fetchGames(selectedDate);
    }, [dateParam]);

    /** Returns today's date string in Eastern Time (NBA schedule timezone, UTC-5). */
    function getTodayET(): string {
        const etMs = Date.now() - 5 * 60 * 60 * 1000;
        const et = new Date(etMs);
        return `${et.getUTCFullYear()}-${String(et.getUTCMonth() + 1).padStart(2, "0")}-${String(et.getUTCDate()).padStart(2, "0")}`;
    }

    const fetchGames = async (targetDate: Date) => {
        setLoading(true);
        try {
            // Compare against ET date — NBA Live API uses ET, not local time
            const isToday = format(targetDate, "yyyy-MM-dd") === getTodayET();

            let games: Game[] = [];

            if (isToday) {
                // Use live scoreboard for today
                const res = await fetch(`${API_URL}/live-scoreboard`);
                if (res.ok) {
                    const data = await res.json();
                    games = data.games ?? [];
                }
            } else {
                // Use DB endpoint — backend already filters by Lisbon date
                const dateStr = format(targetDate, "yyyy-MM-dd");
                const res = await fetch(`${API_URL}/games/?date_str=${dateStr}`);
                if (res.ok) {
                    games = await res.json();
                }
            }

            setGames(games);
        } catch (error) {
            console.error("Error fetching games:", error);
            setGames([]);
        } finally {
            setLoading(false);
        }
    };

    const dateInputRef = useRef<HTMLInputElement>(null);

    const handlePrevDay = () => setSelectedDate(addDays(selectedDate, -1));
    const handleNextDay = () => setSelectedDate(addDays(selectedDate, 1));

    const handleDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.value) {
            setSelectedDate(parseLocalDate(e.target.value));
        }
    };

    const handleGameDetailsClick = (game: Game) => {
        const params = game.game_status_id != null ? `?s=${game.game_status_id}` : "";
        navigate(`/game/${game.id}${params}`);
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
