import { useParams } from "react-router-dom";
import { useEffect, useState } from "react";
import BackButton from "@/components/BackButton";
import PlayerCard, { Player } from "@/components/PlayerCard";
import { PlayerProps } from "@/components/PlayerProps";
import { PlayerStatsGraph } from "@/components/PlayerStatsGraph";

export default function PlayerPage() {
  const { id } = useParams();
  const [player, setPlayer] = useState<Player | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;

    fetch(`http://localhost:8082/players/${id}`)
      .then((res) => res.json())
      .then((data) => setPlayer(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="p-6 text-center text-gray-500">A carregar...</div>;
  if (!player) return <div className="p-6 text-center text-red-500">Jogador não encontrado</div>;

  return (
    <div className="p-6">
      <div className="mb-6">
        <BackButton />
      </div>
      <PlayerCard player={player} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {player.id && <PlayerStatsGraph playerId={player.id} />}
      </div>
    </div>
  );
}
