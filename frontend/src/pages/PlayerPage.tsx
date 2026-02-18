import { useParams, useSearchParams } from "react-router-dom";
import { useEffect, useState } from "react";
import BackButton from "@/components/BackButton";
import PlayerCard, { Player } from "@/components/PlayerCard";
import { PlayerStatsGraph } from "@/components/PlayerStatsGraph";
import DominoEffect from "@/components/DominoEffect";
import RotationPredictor from "@/components/RotationPredictor";
import BlowoutBench from "@/components/BlowoutBench";

export default function PlayerPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const initialStat = searchParams.get("stat") || undefined;
  const [player, setPlayer] = useState<Player | null>(null);
  const [loading, setLoading] = useState(true);

  // State for Sidebar
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  useEffect(() => {
    if (!id) return;

    fetch(`http://localhost:8082/players/${id}`)
      .then((res) => res.json())
      .then((data) => setPlayer(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [id]);

  const handleRefresh = async () => {
    try {
      const res = await fetch("http://localhost:8082/props/refresh", { method: "POST" });
      if (res.ok) {
        // Trigger usage update in PlayerStatsGraph
        setRefreshTrigger(prev => prev + 1);
      }
    } catch (e) {
      console.error("Error refreshing props:", e);
    }
  };

  // Auto-refresh props on mount to ensure fresh lines
  useEffect(() => {
    handleRefresh();
  }, []);

  if (loading) return <div className="p-6 text-center text-gray-500">A carregar...</div>;
  if (!player) return <div className="p-6 text-center text-red-500">Jogador não encontrado</div>;

  return (
    <div className="p-6">
      <div className="mb-6">
        <BackButton />
      </div>

      <div className="flex flex-col xl:flex-row gap-6 mb-6 items-start">
        <div className="flex-1">
          <PlayerCard player={player} />
        </div>
        {/* Next Man Up card — ao lado do PlayerCard */}
        {player.id && (
          <div className="flex flex-col gap-4 xl:w-80">
            <DominoEffect playerId={player.id} playerName={player.name} />
            <RotationPredictor playerId={player.id} />
            <BlowoutBench playerId={player.id} />
          </div>
        )}
      </div>

      {player.id && (
        <PlayerStatsGraph
          playerId={player.id}
          playerName={player.name}
          playerImage={player.image}
          refreshTrigger={refreshTrigger}
          initialStat={initialStat}
        />
      )}
    </div>
  );
}
