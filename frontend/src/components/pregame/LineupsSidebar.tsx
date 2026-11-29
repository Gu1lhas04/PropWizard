import { API_URL } from "../../lib/api";
import React, { useEffect, useState } from "react";

interface Player {
  name: string;
  position: string | null;
  status: "confirmed" | "out" | "questionable" | "doubtful" | "probable";
  is_starter: boolean;
  image_url?: string | null;
  play_percentage?: number;
  is_expected_lineup?: boolean;
  player_id?: number;
  db_name?: string;
}

interface LineupsData {
  away_team: string;
  home_team: string;
  away_players: Player[];
  home_players: Player[];
}

interface LineupsSidebarProps {
  gameId: number | string;
  selectedPlayerId: number | null;
  onPlayerSelect: (player: Player) => void;
}

const statusConfig = {
  confirmed: { bg: "bg-white", border: "border-gray-200", textColor: "text-green-600", opacity: "" },
  probable: { bg: "bg-blue-50", border: "border-blue-200", textColor: "text-blue-600", opacity: "" },
  questionable: { bg: "bg-yellow-50", border: "border-yellow-200", textColor: "text-yellow-600", opacity: "" },
  doubtful: { bg: "bg-orange-50", border: "border-orange-200", textColor: "text-orange-600", opacity: "" },
  out: { bg: "bg-red-50", border: "border-red-200", textColor: "text-red-600", opacity: "opacity-60 grayscale" },
};

function getCategory(player: Player): keyof typeof statusConfig {
  if (player.play_percentage === 0 || player.status === "out") return "out";
  if (player.play_percentage === 25) return "doubtful";
  if (player.play_percentage === 50) return "questionable";
  if (player.play_percentage === 75) return "probable";
  return "confirmed";
}

const getPlayerImage = (player: Player) => {
  if (player.image_url) return player.image_url;
  return `https://ui-avatars.com/api/?name=${encodeURIComponent(player.name)}&background=random&size=64&bold=true`;
};

const PlayerCard: React.FC<{
  player: Player;
  isSelected: boolean;
  onClick: () => void;
  clickable: boolean;
}> = ({ player, isSelected, onClick, clickable }) => {
  const category = getCategory(player);
  const style = statusConfig[category];

  return (
    <div
      onClick={clickable ? onClick : undefined}
      className={`flex items-center gap-3 p-2.5 rounded-lg border transition-all ${style.border} ${style.bg} ${
        clickable ? "cursor-pointer hover:shadow-sm" : "cursor-default opacity-80"
      } ${isSelected ? "ring-2 ring-blue-500 border-blue-400 shadow-md" : ""}`}
    >
      <img
        src={getPlayerImage(player)}
        alt={player.name}
        className={`w-10 h-10 rounded-full object-cover border-2 border-gray-100 ${style.opacity}`}
        onError={(e) => {
          (e.target as HTMLImageElement).src = `https://ui-avatars.com/api/?name=${encodeURIComponent(
            player.name
          )}&background=random&size=64&bold=true`;
        }}
      />
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-1">
          <h4 className="font-semibold text-gray-900 truncate text-sm">{player.name}</h4>
          {player.is_starter && (
            <span className="text-[9px] font-bold bg-gray-900 text-white px-1.5 py-0.5 rounded uppercase tracking-wider flex-shrink-0">
              Starter
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>{player.position || "N/A"}</span>
          <span className={`font-medium capitalize ${style.textColor}`}>
            {player.status}
            {player.play_percentage !== undefined && ` (${player.play_percentage}%)`}
          </span>
        </div>
      </div>
    </div>
  );
};

const TeamLineup: React.FC<{
  teamName: string;
  players: Player[];
  selectedPlayerId: number | null;
  onPlayerSelect: (player: Player) => void;
  accentColor: string;
}> = ({ teamName, players, selectedPlayerId, onPlayerSelect, accentColor }) => {
  const expectedLineup = players.filter((p) => p.is_expected_lineup === true);
  const probable = players.filter((p) => p.play_percentage === 75 && !p.is_expected_lineup);
  const questionable = players.filter((p) => p.play_percentage === 50 && !p.is_expected_lineup);
  const doubtful = players.filter((p) => p.play_percentage === 25 && !p.is_expected_lineup);
  const out = players.filter(
    (p) => (p.play_percentage === 0 || p.status === "out") && !p.is_expected_lineup
  );

  const renderGroup = (
    label: string,
    dotColor: string,
    group: Player[]
  ) => {
    if (group.length === 0) return null;
    return (
      <div>
        <h4 className="text-xs font-bold text-gray-600 mb-2 uppercase tracking-wide flex items-center gap-2">
          <span className={`w-1.5 h-1.5 ${dotColor} rounded-full`}></span>
          {label}
        </h4>
        <div className="space-y-1.5">
          {group.map((player, idx) => (
            <PlayerCard
              key={idx}
              player={player}
              isSelected={!!player.player_id && player.player_id === selectedPlayerId}
              onClick={() => onPlayerSelect(player)}
              clickable={!!player.player_id}
            />
          ))}
        </div>
      </div>
    );
  };

  return (
    <div>
      <h3 className={`text-base font-bold text-gray-800 mb-3 pb-2 border-b-2 ${accentColor}`}>
        {teamName}
      </h3>
      <div className="space-y-4">
        {renderGroup("Titulares Esperados", "bg-green-500", expectedLineup)}
        {renderGroup("Provável (75%)", "bg-blue-500", probable)}
        {renderGroup("Em Dúvida (50%)", "bg-yellow-500", questionable)}
        {renderGroup("Duvidoso (25%)", "bg-orange-500", doubtful)}
        {renderGroup("Fora (0%)", "bg-red-500", out)}
        {expectedLineup.length === 0 &&
          probable.length === 0 &&
          questionable.length === 0 &&
          doubtful.length === 0 &&
          out.length === 0 && (
            <p className="text-sm text-gray-400 italic text-center py-4">
              Nenhuma informação de lineup disponível
            </p>
          )}
      </div>
    </div>
  );
};

const LineupsSidebar: React.FC<LineupsSidebarProps> = ({
  gameId,
  selectedPlayerId,
  onPlayerSelect,
}) => {
  const [lineups, setLineups] = useState<LineupsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchLineups = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`${API_URL}/games/${gameId}/lineups`);
        if (!res.ok) throw new Error("Failed to fetch lineups");
        const data = await res.json();
        setLineups(data.lineups);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    };
    fetchLineups();
  }, [gameId]);

  if (loading) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-5 bg-gray-200 rounded w-1/2"></div>
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-12 bg-gray-100 rounded-lg"></div>
            ))}
          </div>
          <div className="h-5 bg-gray-200 rounded w-1/2 mt-6"></div>
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-12 bg-gray-100 rounded-lg"></div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error || !lineups) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6 text-center text-gray-400 text-sm">
        Não foi possível carregar as lineups.
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white overflow-hidden shadow-sm">
      <div className="px-4 py-3 border-b border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100">
        <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">Lineups</h3>
      </div>
      <div className="p-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <TeamLineup
            teamName={lineups.away_team}
            players={lineups.away_players || []}
            selectedPlayerId={selectedPlayerId}
            onPlayerSelect={onPlayerSelect}
            accentColor="border-blue-500"
          />
          <TeamLineup
            teamName={lineups.home_team}
            players={lineups.home_players || []}
            selectedPlayerId={selectedPlayerId}
            onPlayerSelect={onPlayerSelect}
            accentColor="border-purple-500"
          />
        </div>
      </div>
    </div>
  );
};

export default LineupsSidebar;
