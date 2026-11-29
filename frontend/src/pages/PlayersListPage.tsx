import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import PlayerListItem from "@/components/PlayerListItem";
import AlphabetFilter from "@/components/AlphabetFilter";

interface Player {
  id: number;
  name: string;
  team: string;
  position: string;
  imageUrl: string;
  team_image: string;
  team_id: number;
}

const PlayersListPage: React.FC = () => {
  const [players, setPlayers] = useState<Player[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedLetter, setSelectedLetter] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const LIMIT = 20;
  const navigate = useNavigate();

  const fetchPlayers = async (reset = false) => {
    try {
      setLoading(true);
      const skip = reset ? 0 : page * LIMIT;
      let url = `${API_URL}/players/?skip=${skip}&limit=${LIMIT}`;
      if (selectedLetter) {
        url += `&letter=${selectedLetter}`;
      }

      const res = await fetch(url);
      if (!res.ok) throw new Error("Erro ao carregar jogadores");
      const data: Player[] = await res.json();

      if (data.length < LIMIT) {
        setHasMore(false);
      } else {
        setHasMore(true);
      }

      if (reset) {
        setPlayers(data);
        setPage(1);
      } else {
        setPlayers((prev) => [...prev, ...data]);
        setPage((prev) => prev + 1);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPlayers(true);
  }, [selectedLetter]);

  const handleLoadMore = () => {
    fetchPlayers(false);
  };

  if (loading && players.length === 0)
    return (
      <div className="flex justify-center items-center h-screen text-gray-500">
        Carregando jogadores...
      </div>
    );

  if (error)
    return (
      <div className="flex justify-center items-center h-screen text-red-500">
        {error}
      </div>
    );

  // Client-side filtering removed in favor of server-side filtering
  const filteredPlayers = players;

  return (
    <div className="w-full min-h-screen p-8" style={{ backgroundColor: "var(--pw-bg)" }}>
      {/* Cabeçalho */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between mb-6 gap-4">
        <h1 className="text-4xl font-bold text-gray-800">Jogadores</h1>
        <AlphabetFilter
          selectedLetter={selectedLetter}
          onSelectLetter={setSelectedLetter}
        />
      </div>

      {/* Lista de jogadores */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
        {filteredPlayers.length === 0 && (
          <div className="text-gray-500 col-span-full">Nenhum jogador encontrado</div>
        )}

        {filteredPlayers.map((player) => (
          <PlayerListItem
            key={player.id}
            id={player.id}
            name={player.name}
            team={player.team}
            team_image={player.team_image}
            team_id={player.team_id}
            position={player.position}
            imageUrl={player.imageUrl}
            onClick={() => navigate(`/player/${player.id}`)}
          />
        ))}
      </div>

      {/* Load More Button */}
      {hasMore && !loading && (
        <div className="flex justify-center mt-8">
          <button
            onClick={handleLoadMore}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-semibold"
          >
            Carregar Mais
          </button>
        </div>
      )}

      {loading && (
        <div className="flex justify-center mt-8 text-gray-500">
          Carregando mais jogadores...
        </div>
      )}
    </div>
  );
};

export default PlayersListPage;
