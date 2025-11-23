import React, { useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { useNavigate } from "react-router-dom";
import { GameCard } from "@/components/games/GameCard";

interface Game {
  id: number;
  nba_game_id: string;
  game_date: string;
  home_team: string;
  visitor_team: string;
  home_team_image: string;
  visitor_team_image: string;
  status: string;
  home_score: number | null;
  visitor_score: number | null;
}

const MainContent: React.FC = () => {
  const [liveGames, setLiveGames] = useState<Game[]>([]);
  const [upcomingGames, setUpcomingGames] = useState<Game[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchData = async () => {
      try {
        // 1️⃣ Fetch live games (and upcoming) from our backend proxy endpoint
        const liveRes = await fetch('http://localhost:8082/live-scoreboard');
        let gamesData: Game[] = [];
        if (liveRes.ok) {
          const liveJson = await liveRes.json();
          // liveJson should have a "games" array compatible with our Game interface
          gamesData = liveJson.games || [];
        }

        // No separate upcoming API needed; we will derive live and upcoming from gamesData
        const now = new Date();
        const tenHoursFromNow = new Date(now.getTime() + 10 * 60 * 60 * 1000);

        // ---------- Live games detection ----------
        const isLive = (game: Game) => {
          const status = (game.status || '').toLowerCase();
          const liveKeywords = ['q1', 'q2', 'q3', 'q4', 'ot', 'half', 'period', '1st', '2nd', '3rd', '4th', 'live', 'in-progress', 'playing'];
          const hasLiveKeyword = liveKeywords.some(k => status.includes(k));
          const hasScores = game.home_score !== null && game.visitor_score !== null;
          const isFinished = status.includes('final');
          return (hasLiveKeyword || hasScores) && !isFinished;
        };

        const live: Game[] = [];
        const upcoming: Game[] = [];

        // Helper to parse game time (same as before)
        const getGameTime = (game: Game): Date | null => {
          try {
            const timeMatch = game.status?.match(/(\d{1,2}):(\d{2})\s*(am|pm)/i);
            if (timeMatch) {
              const datePart = game.game_date.split('T')[0];
              let hour = parseInt(timeMatch[1]);
              const minute = parseInt(timeMatch[2]);
              const isPM = timeMatch[3].toLowerCase() === 'pm';
              if (isPM && hour !== 12) hour += 12;
              if (!isPM && hour === 12) hour = 0;
              const dt = new Date(`${datePart}T${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}:00`);
              dt.setHours(dt.getHours() + 5); // ET → UTC
              return dt;
            }
            return new Date(game.game_date);
          } catch (_) { return null; }
        };

        gamesData.forEach(g => {
          if (isLive(g)) {
            live.push(g);
          } else {
            const gameTime = getGameTime(g);
            if (gameTime && gameTime >= now && gameTime <= tenHoursFromNow) {
              upcoming.push(g);
            }
          }
        });

        setLiveGames(live);
        setUpcomingGames(upcoming);
      } catch (error) {
        console.error('Error fetching games:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-8 space-y-8">
      {/* Live Games Section */}
      {liveGames.length > 0 && (
        <div>
          <div className="flex items-center gap-3 mb-4">
            <h3 className="text-2xl font-bold">🔴 Jogos ao Vivo</h3>
            <span className="px-3 py-1 bg-red-100 text-red-700 rounded-full text-sm font-medium animate-pulse">
              LIVE
            </span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {liveGames.map((game) => (
              <GameCard
                key={game.id}
                game={game}
                compact={true}
                onClick={() => {
                  const dateStr = new Date(game.game_date).toLocaleDateString('en-CA');
                  navigate(`/games?date=${dateStr}`);
                }}
              />
            ))}
          </div>
        </div>
      )}

      {/* Upcoming Games Section */}
      <div>
        <h3 className="text-2xl font-bold mb-4">📅 Próximos Jogos</h3>
        {loading ? (
          <p>Carregando jogos...</p>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {upcomingGames.map((game) => (
              <GameCard
                key={game.id}
                game={game}
                compact={true}
                onClick={() => {
                  const targetDate = (game as any).realDate || new Date(game.game_date);
                  const dateStr = targetDate.toLocaleDateString('en-CA');
                  navigate(`/games?date=${dateStr}`);
                }}
              />
            ))}
            {upcomingGames.length === 0 && !loading && (
              <p className="text-gray-500 col-span-full">Nenhum jogo agendado para breve.</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default MainContent;
