import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

interface Team {
  id: number;
  name: string;
  conference: string;
  wins: number;
  losses: number;
  conf_rank: number;
  image: string; // <-- adicionar campo da imagem
}

const TeamsListPage: React.FC = () => {
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const fetchTeams = async () => {
      try {
        const res = await fetch(`${API_URL}/teams/`);
        if (!res.ok) throw new Error("Erro ao carregar equipas");
        const data: Team[] = await res.json();
        setTeams(data);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchTeams();
  }, []);

  if (loading)
    return (
      <div className="flex justify-center items-center h-screen text-gray-500">
        Carregando equipas...
      </div>
    );

  if (error)
    return (
      <div className="flex justify-center items-center h-screen text-red-500">
        {error}
      </div>
    );

  return (
    <div className="w-full min-h-screen p-8" style={{ backgroundColor: "var(--pw-bg)" }}>
      <h1 className="text-4xl font-bold text-gray-800 mb-8 text-center">Equipas NBA</h1>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-8">
        {teams.map((team) => (
          <div
            key={team.id}
            onClick={() => navigate(`/teams/${team.id}`)}
            className="cursor-pointer bg-white rounded-2xl shadow-md hover:shadow-xl transition transform hover:-translate-y-1 flex flex-col items-center p-6"
          >
            {team.image && (
              <img
                src={team.image}
                alt={team.name}
                className="w-24 h-24 object-contain mb-4 rounded-full border border-gray-200"
              />
            )}
            <h2 className="text-xl font-bold text-gray-800 mb-1 text-center">{team.name}</h2>
            <p className="text-gray-500 mb-2 text-center">
              {team.conference} | Rank: {team.conf_rank}
            </p>
            <p className="text-gray-700 font-medium text-center">
              {team.wins} - {team.losses}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};

export default TeamsListPage;
