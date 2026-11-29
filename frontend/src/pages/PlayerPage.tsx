import { API_URL } from "../lib/api";
import { useParams, useSearchParams } from "react-router-dom";
import { useEffect, useState } from "react";
import BackButton from "@/components/BackButton";
import PlayerCard, { Player } from "@/components/PlayerCard";
import { PlayerStatsGraph } from "@/components/PlayerStatsGraph";
import DominoEffect from "@/components/DominoEffect";
import RotationPredictor from "@/components/RotationPredictor";
import { ShotZoneChart } from "@/components/ShotZoneChart";
import { DefensiveZoneChart } from "@/components/DefensiveZoneChart";

export default function PlayerPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const initialStat = searchParams.get("stat") || undefined;
  const [player, setPlayer] = useState<Player | null>(null);
  const [loading, setLoading] = useState(true);
  const numericId = id ? parseInt(id, 10) : null;

  // State for Sidebar
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  useEffect(() => {
    if (!id) return;

    fetch(`${API_URL}/players/${id}`)
      .then((res) => res.json())
      .then((data) => setPlayer(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [id]);

  const handleRefresh = async () => {
    try {
      const res = await fetch(`${API_URL}/props/refresh`, { method: "POST" });
      if (res.ok) {
        // Trigger usage update in PlayerStatsGraph
        setRefreshTrigger(prev => prev + 1);
      }
    } catch (e) {
      console.error("Error refreshing props:", e);
    }
  };

  if (!loading && !player) return <div className="p-6 text-center text-red-500">Jogador não encontrado</div>;

  return (
    <div className="p-6">
      <div className="mb-6">
        <BackButton />
      </div>

      {/* Todos os cards na mesma linha */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-4 gap-6 mb-6 items-start">
        <div className="xl:col-span-2">
          {player ? <PlayerCard player={player} /> : <div className="h-32 rounded-xl bg-gray-100 animate-pulse" />}
        </div>
        {player?.id && <RotationPredictor playerId={player.id} />}
        {player?.id && <DominoEffect playerId={player.id} playerName={player.name} />}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 mb-6">
        <div className="xl:col-span-2">
          {numericId && (
            <PlayerStatsGraph
              playerId={numericId}
              playerName={player?.name}
              playerImage={player?.image}
              refreshTrigger={refreshTrigger}
              initialStat={initialStat}
            />
          )}
        </div>
        <div className="flex flex-col gap-6">
          {numericId && <ShotZoneChart playerId={numericId} />}
          {numericId && <DefensiveZoneChart playerId={numericId} />}
        </div>
      </div>
    </div>
  );
}
