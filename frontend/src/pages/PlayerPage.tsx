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
    <div className="p-3 md:p-6">
      {/* 1) quem é o jogador (compacto) */}
      <div className="flex items-start gap-3 mb-3 md:mb-6">
        <div className="shrink-0 pt-1"><BackButton /></div>
        <div className="flex-1 min-w-0">
          {player ? <PlayerCard player={player} /> : <div className="h-24 rounded-xl animate-pulse" style={{ backgroundColor: "var(--pw-surface)" }} />}
        </div>
      </div>

      {/* 2) o mais importante: o gráfico (com as zonas de lançamento ao lado no computador) */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 md:gap-6 mb-4 md:mb-6">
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
        <div className="hidden xl:flex flex-col gap-6">
          {numericId && <ShotZoneChart playerId={numericId} />}
          {numericId && <DefensiveZoneChart playerId={numericId} />}
        </div>
      </div>

      {/* 3) o resto: minutos previstos, efeito dominó e (no telemóvel/tablet) as zonas */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 md:gap-6 items-start">
        {player?.id && <RotationPredictor playerId={player.id} />}
        {player?.id && <DominoEffect playerId={player.id} playerName={player.name} />}
        {numericId && <div className="xl:hidden"><ShotZoneChart playerId={numericId} /></div>}
        {numericId && <div className="xl:hidden"><DefensiveZoneChart playerId={numericId} /></div>}
      </div>
    </div>
  );
}
