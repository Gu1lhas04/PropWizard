import { API_URL } from "../../lib/api";
import React, { useEffect, useState } from "react";

interface H2HTeam {
  id: number;
  name: string;
  image: string | null;
  wins: number;
  avg_score: number;
}

interface RecentGame {
  game_date: string;
  home_team: string;
  home_score: number;
  visitor_team: string;
  visitor_score: number;
}

interface H2HData {
  home_team: H2HTeam;
  visitor_team: H2HTeam;
  games_played: number;
  recent_games: RecentGame[];
}

interface HeadToHeadProps {
  gameId: number | string;
}

const HeadToHead: React.FC<HeadToHeadProps> = ({ gameId }) => {
  const [data, setData] = useState<H2HData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchH2H = async () => {
      setLoading(true);
      try {
        const res = await fetch(`${API_URL}/games/${gameId}/head-to-head`);
        if (!res.ok) throw new Error("Failed to fetch H2H");
        const json = await res.json();
        setData(json);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    };
    fetchH2H();
  }, [gameId]);

  if (loading) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-5 bg-gray-200 rounded w-1/3"></div>
          <div className="h-20 bg-gray-100 rounded"></div>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6 text-center text-gray-400 text-sm">
        Sem dados de confronto direto disponíveis.
      </div>
    );
  }

  if (data.games_played === 0) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6 text-center text-gray-400 text-sm">
        Nenhum confronto direto encontrado esta temporada.
      </div>
    );
  }

  const { home_team, visitor_team, games_played, recent_games } = data;
  const totalWins = home_team.wins + visitor_team.wins;
  const homePct = totalWins > 0 ? (home_team.wins / totalWins) * 100 : 50;

  return (
    <div className="rounded-xl border border-gray-200 bg-white overflow-hidden shadow-sm">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100">
        <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">
          Confronto Direto (H2H)
        </h3>
        <p className="text-xs text-gray-500 mt-0.5">{games_played} jogos esta temporada</p>
      </div>

      {/* Wins comparison bar */}
      <div className="p-4">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            {visitor_team.image && (
              <img src={visitor_team.image} alt={visitor_team.name} className="w-6 h-6 object-contain" />
            )}
            <span className="text-sm font-bold text-gray-800">{visitor_team.wins}W</span>
          </div>
          <span className="text-xs text-gray-400 font-medium">Vitórias</span>
          <div className="flex items-center gap-2">
            <span className="text-sm font-bold text-gray-800">{home_team.wins}W</span>
            {home_team.image && (
              <img src={home_team.image} alt={home_team.name} className="w-6 h-6 object-contain" />
            )}
          </div>
        </div>

        <div className="w-full h-3 bg-gray-200 rounded-full overflow-hidden flex">
          <div
            className="bg-gradient-to-r from-blue-500 to-blue-600 h-full transition-all duration-500"
            style={{ width: `${100 - homePct}%` }}
          />
          <div
            className="bg-gradient-to-r from-purple-500 to-purple-600 h-full transition-all duration-500"
            style={{ width: `${homePct}%` }}
          />
        </div>

        {/* Average scores */}
        <div className="flex items-center justify-between mt-3">
          <div className="text-center">
            <div className="text-lg font-black text-gray-800">{visitor_team.avg_score}</div>
            <div className="text-[10px] text-gray-500 uppercase font-bold">Avg Pts</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-black text-gray-800">{home_team.avg_score}</div>
            <div className="text-[10px] text-gray-500 uppercase font-bold">Avg Pts</div>
          </div>
        </div>
      </div>

      {/* Recent games */}
      {recent_games.length > 0 && (
        <div className="border-t border-gray-200">
          <div className="px-4 py-2 bg-gray-50">
            <span className="text-xs font-bold text-gray-600 uppercase tracking-wide">Últimos Jogos</span>
          </div>
          <div className="divide-y divide-gray-100">
            {recent_games.map((g, idx) => {
              const homeWon = g.home_score > g.visitor_score;
              const dateStr = new Date(g.game_date).toLocaleDateString("pt-PT", {
                day: "2-digit",
                month: "short",
              });
              return (
                <div key={idx} className="px-4 py-2.5 flex items-center justify-between text-sm">
                  <span className="text-xs text-gray-400 w-16">{dateStr}</span>
                  <div className="flex items-center gap-2 flex-1 justify-center">
                    <span className={`font-semibold ${!homeWon ? "text-gray-900" : "text-gray-500"}`}>
                      {g.visitor_team.split(" ").pop()}
                    </span>
                    <span className="font-black text-gray-800">
                      {g.visitor_score} - {g.home_score}
                    </span>
                    <span className={`font-semibold ${homeWon ? "text-gray-900" : "text-gray-500"}`}>
                      {g.home_team.split(" ").pop()}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

export default HeadToHead;
