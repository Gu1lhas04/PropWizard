import React, { useState } from "react";
import { useGameInfo } from "../api/queries";
import { useParams, useSearchParams } from "react-router-dom";
import GameLivePage from "./GameLivePage";
import GamePreview from "@/components/pregame/GamePreview";


const GamePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const { data: gameInfo = null, isLoading: loading, isError: error } = useGameInfo(id);
  const [mountedAt] = useState(() => Date.now());

  if (loading) {
    return (
      <div
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: "var(--pw-bg)" }}
      >
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error || !gameInfo) {
    // Fallback to live page on error
    return <GameLivePage />;
  }

  // If game_status_id was passed from the games list, trust it — avoids relying on stale DB status
  const statusParam = searchParams.get("s");
  if (statusParam !== null) {
    const statusId = parseInt(statusParam, 10);
    if (statusId === 1) return <GamePreview gameInfo={gameInfo} />;
    if (statusId >= 2) return <GameLivePage />;
  }

  // Fallback: determine page from DB data (for direct navigation without ?s= param)
  const status = gameInfo.status || "";

  // Extract YYYY-MM-DD from game_date and compare with today's ET date.
  // Use ET offset to match NBA schedule timezone (prevents off-by-one at midnight).
  // Datas no fuso de Nova Iorque (calendário da NBA), com o horário de verão certo.
  // O game_date é a hora de início em UTC: um jogo às 21:00 ET já é o dia seguinte em UTC.
  const etDay = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" });
  const gameDateStr = gameInfo.game_date ? etDay.format(new Date(gameInfo.game_date)) : null;
  const todayET = etDay.format(new Date(mountedAt));
  const isFutureDate = gameDateStr ? gameDateStr > todayET : false;

  const isScheduled =
    isFutureDate &&
    (status.startsWith("SCHEDULED:") ||
      status.includes("ET") ||
      status.includes("PM") ||
      status.includes("AM"));

  if (isScheduled) {
    return <GamePreview gameInfo={gameInfo} />;
  }

  // Live or Final → use the existing GameLivePage
  return <GameLivePage />;
};

export default GamePage;
