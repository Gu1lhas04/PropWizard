import type { LineupPlayer } from "../../api/types";
import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import BackButton from "@/components/BackButton";
import LineupsSidebar from "./LineupsSidebar";
import HeadToHead from "./HeadToHead";
import TopProps from "./TopProps";
import BlowoutRisk from "@/components/BlowoutRisk";
import RotationPredictor from "@/components/RotationPredictor";
import DominoEffect from "@/components/DominoEffect";
import BlowoutBench from "@/components/BlowoutBench";

interface GameInfo {
  id: number;
  nba_game_id: string;
  game_date: string;
  status: string;
  home_team_id: number;
  home_team_name: string;
  home_team_image: string | null;
  visitor_team_id: number;
  visitor_team_name: string;
  visitor_team_image: string | null;
  home_score: number | null;
  visitor_score: number | null;
}

interface SelectedPlayer {
  player_id: number;
  name: string;
  position: string | null;
  image_url?: string | null;
}

interface GamePreviewProps {
  gameInfo: GameInfo;
}

const GamePreview: React.FC<GamePreviewProps> = ({ gameInfo }) => {
  const [selectedPlayer, setSelectedPlayer] = useState<SelectedPlayer | null>(null);

  const handlePlayerSelect = (player: LineupPlayer) => {
    if (!player.player_id) return;
    if (selectedPlayer?.player_id === player.player_id) {
      setSelectedPlayer(null);
      return;
    }
    setSelectedPlayer({
      player_id: player.player_id,
      name: player.db_name || player.name,
      position: player.position,
      image_url: player.image_url,
    });
  };

  const gameDate = new Date(gameInfo.game_date);
  const dateStr = gameDate.toLocaleDateString("pt-PT", {
    weekday: "long",
    day: "2-digit",
    month: "long",
  });
  const timeStr = gameDate.toLocaleTimeString("pt-PT", {
    hour: "2-digit",
    minute: "2-digit",
  });

  // NBA team logos
  const homeLogo = gameInfo.home_team_image
    || `https://cdn.nba.com/logos/nba/${gameInfo.home_team_id}/global/L/logo.svg`;
  const visitorLogo = gameInfo.visitor_team_image
    || `https://cdn.nba.com/logos/nba/${gameInfo.visitor_team_id}/global/L/logo.svg`;

  return (
    <div className="min-h-screen p-4 md:p-6" style={{ backgroundColor: "var(--pw-bg)" }}>
      {/* Header */}
      <header className="mb-6">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 md:p-6">
          <BackButton />
          <div className="flex flex-col md:flex-row items-center justify-between gap-6 mt-2">
            {/* Visitor Team */}
            <div className="text-center flex-1 flex flex-col items-center">
              <img
                src={visitorLogo}
                alt={gameInfo.visitor_team_name}
                className="w-16 h-16 object-contain mb-2"
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = "none";
                }}
              />
              <h2 className="text-lg md:text-xl font-bold text-gray-900">
                {gameInfo.visitor_team_name}
              </h2>
            </div>

            {/* Game Info */}
            <div className="flex flex-col items-center gap-1">
              <div className="px-3 py-1 bg-amber-100 text-amber-800 rounded-full text-xs font-bold uppercase">
                Pre-Game
              </div>
              <div className="text-sm font-semibold text-gray-700 capitalize">{dateStr}</div>
              <div className="text-2xl font-black text-gray-900">{timeStr}</div>
            </div>

            {/* Home Team */}
            <div className="text-center flex-1 flex flex-col items-center">
              <img
                src={homeLogo}
                alt={gameInfo.home_team_name}
                className="w-16 h-16 object-contain mb-2"
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = "none";
                }}
              />
              <h2 className="text-lg md:text-xl font-bold text-gray-900">
                {gameInfo.home_team_name}
              </h2>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content: Analytics Sidebar (left) + Lineups (right) */}
      <div className="flex flex-col lg:flex-row gap-6">
        {/* Analytics Sidebar — smaller, left */}
        <div className="w-full lg:w-[320px] flex-shrink-0 space-y-6">
          <BlowoutRisk gameId={gameInfo.id} />
          <HeadToHead gameId={gameInfo.id} />
          <TopProps homeTeamId={gameInfo.home_team_id} visitorTeamId={gameInfo.visitor_team_id} />
        </div>

        {/* Lineups + Player Analytics — larger, right */}
        <div className="flex-1 space-y-6">
          <LineupsSidebar
            gameId={gameInfo.id}
            selectedPlayerId={selectedPlayer?.player_id ?? null}
            onPlayerSelect={handlePlayerSelect}
          />

          {/* Player Analytics Panel */}
          <AnimatePresence mode="wait">
            {selectedPlayer && (
              <motion.div
                key={selectedPlayer.player_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className="space-y-6"
              >
                {/* Player Header */}
                <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-4 flex items-center gap-4">
                  <img
                    src={
                      selectedPlayer.image_url ||
                      `https://ui-avatars.com/api/?name=${encodeURIComponent(
                        selectedPlayer.name
                      )}&background=random&size=64&bold=true`
                    }
                    alt={selectedPlayer.name}
                    className="w-16 h-16 rounded-full object-cover border-2 border-gray-100"
                    onError={(e) => {
                      (e.target as HTMLImageElement).src = `https://ui-avatars.com/api/?name=${encodeURIComponent(
                        selectedPlayer.name
                      )}&background=random&size=64&bold=true`;
                    }}
                  />
                  <div>
                    <h3 className="text-lg font-bold text-gray-900">{selectedPlayer.name}</h3>
                    <p className="text-sm text-gray-500">{selectedPlayer.position || "N/A"}</p>
                  </div>
                  <button
                    onClick={() => setSelectedPlayer(null)}
                    className="ml-auto text-gray-400 hover:text-gray-600 transition-colors text-sm font-medium"
                  >
                    Fechar
                  </button>
                </div>

                <RotationPredictor playerId={selectedPlayer.player_id} />

                <DominoEffect
                  playerId={selectedPlayer.player_id}
                  playerName={selectedPlayer.name}
                />

                <BlowoutBench playerId={selectedPlayer.player_id} />
              </motion.div>
            )}
          </AnimatePresence>

          {!selectedPlayer && (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-8 text-center">
              <div className="text-4xl mb-3 opacity-20">👤</div>
              <h3 className="text-base font-bold text-gray-700 mb-1">
                Seleciona um Jogador
              </h3>
              <p className="text-sm text-gray-400">
                Clica num jogador nas lineups para ver análises detalhadas.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default GamePreview;
