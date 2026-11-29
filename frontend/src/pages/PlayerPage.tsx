import { useParams, useSearchParams } from "react-router-dom";
import { usePlayer } from "../api/queries";
import BackButton from "@/components/BackButton";
import PlayerCard from "@/components/PlayerCard";
import { PlayerStatsGraph } from "@/components/PlayerStatsGraph";
import DominoEffect from "@/components/DominoEffect";
import RotationPredictor from "@/components/RotationPredictor";
import { ShotZoneChart } from "@/components/ShotZoneChart";
import { DefensiveZoneChart } from "@/components/DefensiveZoneChart";

export default function PlayerPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const initialStat = searchParams.get("stat") || undefined;
  const { data: player = null, isLoading: loading } = usePlayer(id);
  const numericId = id ? parseInt(id, 10) : null;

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
              key={numericId}
              playerId={numericId}
              playerName={player?.name}
              playerImage={player?.image}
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
