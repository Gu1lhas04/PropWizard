import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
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
  const [gameInfo, setGameInfo] = useState<GameInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!id) return;
    const fetchInfo = async () => {
      setLoading(true);
      try {
        const res = await fetch(`http://localhost:8082/games/${id}/info`);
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

  // Determine if game is scheduled (not started)
  const status = gameInfo.status || "";
  const isScheduled =
    status.startsWith("SCHEDULED:") ||
    status.includes("ET") ||
    status.includes("PM") ||
    status.includes("AM");

  const isFinal = status.toLowerCase().includes("final");
  const isLive = !isScheduled && !isFinal;

  if (isScheduled) {
    return <GamePreview gameInfo={gameInfo} />;
  }

  // Live or Final → use the existing GameLivePage
  return <GameLivePage />;
};

export default GamePage;
