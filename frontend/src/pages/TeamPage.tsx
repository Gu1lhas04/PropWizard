import { API_URL } from "../lib/api";
// TeamPage.tsx
import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import BackButton from "@/components/BackButton";
import PlayerListItem from "@/components/PlayerListItem";

interface Player {
  id: number;
  name: string;
  position: string;
  image: string;
  age: number;
  height_cm: number;
  weight_kg: number;
}

interface Team {
  id: number;
  name: string;
  conference: string;
  wins: number;
  losses: number;
  conf_rank: number;
  image: string; // imagem da equipa
  roster: Player[];
  next_game?: {
    id: number;
    date: string;
    home_team: string;
    visitor_team: string;
    home_team_image: string;
    visitor_team_image: string;
    is_home: boolean;
  };
}

const TeamPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [team, setTeam] = useState<Team | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const fetchTeam = async () => {
      try {
        const res = await fetch(`${API_URL}/teams/${id}`);
        if (!res.ok) throw new Error("Erro ao carregar detalhes da equipa");
        const data: Team = await res.json();
        setTeam(data);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchTeam();
  }, [id]);

  if (loading)
    return (
      <div className="flex justify-center items-center h-screen text-gray-500">
        Carregando detalhes da equipa...
      </div>
    );

  if (error)
    return (
      <div className="flex justify-center items-center h-screen text-red-500">
        {error}
      </div>
    );

  if (!team) return <div className="text-center">Equipa não encontrada</div>;

  return (
    <div className="w-full min-h-screen p-8" style={{ backgroundColor: "var(--pw-bg)" }}>
      {/* Botão voltar */}
      <div className="mb-6">
        <BackButton />
      </div>

      {/* Cabeçalho da equipa */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-6 mb-8 bg-white p-6 rounded shadow">
        <div className="flex items-center gap-6">
          {team.image && (
            <img
              src={team.image}
              alt={team.name}
              className="w-32 h-32 object-cover rounded-full"
            />
          )}
          <div>
            <h1 className="text-4xl font-bold">{team.name}</h1>
            <p className="text-gray-600 mt-1">
              {team.conference} | {team.wins}-{team.losses} | Rank: {team.conf_rank}
            </p>
          </div>
        </div>

        {/* Próximo Jogo (Integrated) */}
        {team.next_game && (
          <div
            className="flex flex-col items-end justify-center bg-gray-50 p-6 rounded-xl border border-gray-100 cursor-pointer hover:bg-gray-100 transition-colors min-w-[250px]"
            onClick={() => navigate(`/game/${team.next_game?.id}`)}
          >
            <div className="text-xs font-bold text-gray-500 uppercase mb-2 tracking-wider">Próximo Jogo</div>

            <div className="flex items-center gap-4 mb-2">
              <span className="text-2xl font-bold text-gray-400">
                {team.next_game.is_home ? "vs" : "@"}
              </span>

              <div className="flex flex-col items-center">
                <img
                  src={team.next_game.is_home ? team.next_game.visitor_team_image : team.next_game.home_team_image}
                  alt={team.next_game.is_home ? team.next_game.visitor_team : team.next_game.home_team}
                  className="w-16 h-16 object-contain"
                />
                <span className="text-lg font-bold mt-1 text-gray-900">
                  {team.next_game.is_home ? team.next_game.visitor_team : team.next_game.home_team}
                </span>
              </div>
            </div>

            <div className="text-right">
              <div className="text-base font-semibold text-gray-800">
                {new Date(team.next_game.date).toLocaleDateString('pt-PT', { weekday: 'long', day: 'numeric', month: 'short' })}
              </div>
              <div className="text-sm text-blue-600 font-bold">
                {new Date(team.next_game.date).toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit' })}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Roster */}
      <h2 className="text-2xl font-semibold mb-4">Roster</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
        {team.roster.map((player) => (
          <PlayerListItem
            key={player.id}
            id={player.id}
            name={player.name}
            imageUrl={player.image}
            position={player.position}
            onClick={() => navigate(`/player/${player.id}`)}
          />
        ))}
      </div>
    </div>
  );
};

export default TeamPage;
