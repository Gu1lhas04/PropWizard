import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import GameLivePage from "./GameLivePage";
import GamePreview from "@/components/pregame/GamePreview";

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

const GamePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const [gameInfo, setGameInfo] = useState<GameInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!id) return;
    const fetchInfo = async () => {
      setLoading(true);
      try {
        const res = await fetch(`${API_URL}/games/${id}/info`);
        if (!res.ok) throw new Error("Failed");
        const data = await res.json();
        setGameInfo(data);
      } catch {
        setError(true);
      } finally {
        setLoading(false);
      }
    };
    fetchInfo();
  }, [id]);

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
  const gameDateStr = gameInfo.game_date
    ? String(gameInfo.game_date).split("T")[0]
    : null;
  const etMs = Date.now() - 4 * 60 * 60 * 1000; // EDT = UTC-4
  const etDate = new Date(etMs);
  const todayET = `${etDate.getUTCFullYear()}-${String(etDate.getUTCMonth() + 1).padStart(2, "0")}-${String(etDate.getUTCDate()).padStart(2, "0")}`;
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
