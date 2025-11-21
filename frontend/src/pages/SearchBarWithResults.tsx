import React, { useState, useEffect } from "react";
import { FiSearch } from "react-icons/fi";
import { useNavigate } from "react-router-dom";


interface Player {
  player_id: number;
  name: string;
  image: string;
  team_name?: string;
  position?: string;
  age?: number;
  height_cm?: number;
  weight_kg?: number;
}

interface Team {
  team_id: number;
  name: string;
  image: string;
}

const API_BASE = "http://localhost:8082/api/search";

const SearchBarWithResults: React.FC = () => {
  const [query, setQuery] = useState("");
  const [players, setPlayers] = useState<Player[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(false);
  const [showResults, setShowResults] = useState(false);
  const navigate = useNavigate();


  useEffect(() => {
    if (!query) {
      setPlayers([]);
      setTeams([]);
      setShowResults(false);
      return;
    }

    const timeoutId = setTimeout(async () => {
      setLoading(true);
      try {
        const [playersRes, teamsRes] = await Promise.all([
          fetch(`${API_BASE}/players?query=${query}`),
          fetch(`${API_BASE}/teams?query=${query}`)
        ]);
        const playersData = await playersRes.json();
        const teamsData = await teamsRes.json();

        setPlayers(playersData);
        setTeams(teamsData);
        setShowResults(true);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [query]);

  return (
    <div className="relative w-full max-w-3xl mx-auto">
      
      {/* SEARCH BAR */}
      <div className="flex items-center bg-white shadow-md border rounded-full px-5 py-3 gap-3 transition-all">
        <FiSearch className="text-gray-400 w-5 h-5" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Pesquisar jogadores ou equipas..."
          className="flex-1 bg-transparent focus:outline-none text-gray-700"
        />
      </div>

      {/* RESULTS DROPDOWN */}
      {showResults && (
          <div
            className="
              absolute 
              top-full 
              left-0 
              right-0 
              mt-2
              bg-white 
              shadow-xl 
              rounded-xl 
              border 
              p-3 
              z-50 
              max-h-80 
              overflow-y-auto
              scrollbar-thin
              scrollbar-thumb-gray-300
              scrollbar-track-transparent
              hover:scrollbar-thumb-gray-400
              animate-fadeIn
            "
          >
        
          {loading && (
            <div className="p-4 text-center text-gray-500">A carregar...</div>
          )}

          {/* PLAYERS */}
          {players.length > 0 && (
            <>
              <h3 className="px-2 py-2 text-sm font-semibold text-gray-600">
                Jogadores
              </h3>

              {players.map((p) => (
                <div
                key={p.player_id}
                className="flex items-center gap-4 p-3 hover:bg-gray-100 rounded-lg cursor-pointer transition"
                onClick={() => {
                  // navega para a página do jogador
                  navigate(`/player/${p.player_id}`);
                  // fecha os resultados
                  setShowResults(false);
                  // opcional: limpa a barra de pesquisa
                  setQuery("");
                  setPlayers([]);
                  setTeams([]);
                }}
              >
                  <img
                    src={`https://cdn.nba.com/headshots/nba/latest/260x190/${p.player_id}.png`}
                    alt={p.name}
                    className="w-14 h-14 rounded-full object-cover"
                    style={{ imageRendering: "crisp-edges" }}
                  />
                  <div>
                    <div className="font-semibold text-gray-800">{p.name}</div>
                    <div className="text-sm text-gray-500">
                      {p.team_name && `${p.team_name} • `}
                      {p.position && `${p.position} • `}
                      {p.age && `${p.age} anos`}
                    </div>
                  </div>
                </div>
              ))}
            </>
          )}

          {/* TEAMS */}
          {teams.length > 0 && (
            <>
              <h3 className="px-2 py-2 text-sm font-semibold text-gray-600 mt-3">
                Equipas
              </h3>

              {teams.map((t) => (
                <div
                key={t.team_id}
                className="flex items-center gap-4 p-3 hover:bg-gray-100 rounded-lg cursor-pointer transition"
                onClick={() => {
                  setShowResults(false);
                  setQuery("");
                  setPlayers([]);
                  setTeams([]);
                  // aqui podes navegar se tiveres página da equipa
                  // navigate(`/team/${t.team_id}`);
                }}
              >
                  <img
                    src={t.image}
                    alt={t.name}
                    className="w-14 h-14 object-contain rounded-lg"
                  />
                  <div className="font-semibold text-gray-800">{t.name}</div>
                </div>
              ))}
            </>
          )}

          {players.length === 0 && teams.length === 0 && !loading && (
            <div className="p-4 text-center text-gray-500">Sem resultados</div>
          )}
        </div>
      )}
    </div>
  );
};

export default SearchBarWithResults;
