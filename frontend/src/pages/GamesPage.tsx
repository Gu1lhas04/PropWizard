import React, { useMemo, useRef, useState } from "react";
import { useGamesList, useLiveScoreboard } from "../api/queries";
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
    const [mountedAt] = useState(() => Date.now());
    const [searchParams] = useSearchParams();

    // Derive selectedDate directly from URL — no separate state needed
    const dateParam = searchParams.get("date");
    const selectedDate = dateParam ? parseLocalDate(dateParam) : new Date();

    const setSelectedDate = (date: Date) => {
        navigate(`/games?date=${format(date, "yyyy-MM-dd")}`, { replace: true });
    };

    // Jogos do dia (calendário de Lisboa, da BD). O placar ao vivo da NBA segue o "dia de
    // jogo" de Nova Iorque e só muda por volta do meio-dia ET — usá-lo como lista fazia
    // aparecer os jogos de ontem à noite e não os de hoje. Serve só para atualizar
    // resultado/relógio dos jogos deste dia que estão a decorrer ou acabaram há pouco.
    const dateStr = format(selectedDate, "yyyy-MM-dd");
    const todayStr = format(new Date(mountedAt), "yyyy-MM-dd");
    const yesterdayStr = format(addDays(new Date(mountedAt), -1), "yyyy-MM-dd");
    const isRecent = dateStr === todayStr || dateStr === yesterdayStr;

    const byDate = useGamesList(dateStr);
    const live = useLiveScoreboard(isRecent ? 30_000 : false, isRecent);

    const games = useMemo(() => {
        const liveById = new Map((live.data ?? []).map((g) => [g.nba_game_id, g]));
        return ((byDate.data ?? []) as Game[]).map((g) => {
            const l = liveById.get(g.nba_game_id);
            if (!l || !l.game_status_id || l.game_status_id < 2) return g;  // por começar: manter a hora da BD
            return {
                ...g,
                status: l.status,
                game_status_id: l.game_status_id,
                home_score: l.home_score,
                visitor_score: l.visitor_score,
            };
        });
    }, [byDate.data, live.data]);
    const loading = byDate.isLoading;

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
        <div className="p-3 md:p-8 min-h-screen" style={{ backgroundColor: "var(--pw-bg)" }}>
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
