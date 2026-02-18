import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { FiActivity, FiClock } from "react-icons/fi";
import { GameCard } from "@/components/games/GameCard";
import { useSweatStation, type SweatBet, type SweatBetProp } from "@/context/SweatStationContext";

interface Game {
  id: number;
  nba_game_id: string;
  game_date: string;
  home_team: string;
  visitor_team: string;
  home_team_image: string;
  visitor_team_image: string;
  status: string;
  game_status_id?: number;
  live_period?: number;
  live_clock?: string;
  home_score: number | null;
  visitor_score: number | null;
}

interface TopProp {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_name: string;
  team_image: string | null;
  stat_label: string;
  line: number;
  hit_rate: number;
  hits: number;
  under_hit_rate: number;
  under_hits: number;
  total_games: number;
  player_avg: number;
  over_odds: number | null;
  under_odds: number | null;
}

// ── Compact bet card for dashboard (grouped by bet) ─────────────────────

function CompactPropRow({ prop }: { prop: SweatBetProp }) {
  const isOver = prop.selection === "OVER";
  const progressPct = Math.min(prop.progress * 100, 100);

  return (
    <div className="py-1.5">
      <div className="flex items-center gap-2 mb-1">
        <img
          src={prop.playerImage || "https://via.placeholder.com/20"}
          alt={prop.playerName}
          className="w-5 h-5 rounded-full object-cover"
        />
        <span className="font-semibold text-xs truncate flex-1" style={{ color: "var(--pw-text)" }}>
          {prop.playerName}
        </span>
        {prop.opponentImage && (
          <img src={prop.opponentImage} alt={prop.opponent} className="w-4 h-4 object-contain" />
        )}
        {prop.gameStatus === 2 && (
          <span
            className="text-[9px] font-bold px-1 py-0.5 rounded-full animate-pulse"
            style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
          >
            Q{prop.period}
          </span>
        )}
        {prop.gameStatus === 3 && (
          <span
            className="text-[9px] font-bold px-1 py-0.5 rounded-full"
            style={{
              backgroundColor: prop.result === "WON" ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
              color: prop.result === "WON" ? "var(--pw-success-text)" : "var(--pw-danger-text)",
            }}
          >
            {prop.result === "WON" ? "W" : "L"}
          </span>
        )}
      </div>

      <div className="flex items-center justify-between text-[10px] mb-0.5">
        <div className="flex items-center gap-1.5">
          <span
            className="px-1 py-0.5 rounded font-medium"
            style={{ backgroundColor: "var(--pw-badge-bg)", color: "var(--pw-badge-text)" }}
          >
            {prop.statLabel}
          </span>
          <span
            className="font-bold px-1 py-0.5 rounded"
            style={{
              backgroundColor: isOver ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
              color: isOver ? "var(--pw-success-text)" : "var(--pw-danger-text)",
            }}
          >
            {prop.selection}
          </span>
        </div>
        <span className="font-bold" style={{ color: "var(--pw-text)" }}>
          {prop.gameStatus >= 2 ? `${prop.currentValue} / ` : ""}{prop.line}
        </span>
      </div>

      {prop.gameStatus === 2 && (
        <>
          <div className="w-full rounded-full h-1 mb-0.5" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
            <div
              className="h-1 rounded-full transition-all duration-500"
              style={{
                width: `${progressPct}%`,
                backgroundColor: prop.onPace ? "var(--pw-success)" : "var(--pw-warning, #f59e0b)",
              }}
            />
          </div>
          <div className="flex items-center justify-between text-[9px]">
            <span
              className="font-bold px-1 py-0.5 rounded"
              style={{
                backgroundColor: prop.onPace ? "var(--pw-success-bg)" : "var(--pw-danger-bg)",
                color: prop.onPace ? "var(--pw-success-text)" : "var(--pw-danger-text)",
              }}
            >
              {prop.onPace ? "On Pace" : "Behind"}
            </span>
            <span style={{ color: "var(--pw-text-muted)" }}>Proj: {prop.projectedValue.toFixed(1)}</span>
          </div>
        </>
      )}

      {prop.gameStatus === 1 && prop.gameDate && (
        <div className="flex items-center gap-1 text-[9px]" style={{ color: "var(--pw-text-muted)" }}>
          <FiClock className="w-2.5 h-2.5" />
          {new Date(prop.gameDate).toLocaleDateString("pt-PT", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
        </div>
      )}
    </div>
  );
}

function SweatCompactBetCard({ bet }: { bet: SweatBet }) {
  const isParlay = bet.items.length > 1;
  const hasLive = bet.items.some((i) => i.gameStatus === 2);

  return (
    <div
      className="rounded-xl border overflow-hidden"
      style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
    >
      {/* Bet header */}
      <div
        className="flex items-center justify-between px-3 py-1.5"
        style={{ backgroundColor: "var(--pw-surface-alt)", borderBottom: "1px solid var(--pw-border)" }}
      >
        <div className="flex items-center gap-1.5">
          <span className="font-bold text-[10px]" style={{ color: "var(--pw-text)" }}>
            {isParlay ? `Multipla (${bet.items.length})` : "Simples"}
          </span>
          {hasLive && (
            <span
              className="px-1 py-0.5 rounded-full text-[9px] font-bold animate-pulse"
              style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
            >
              LIVE
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 text-[10px]" style={{ color: "var(--pw-text-muted)" }}>
          <span>&euro;{bet.wager.toFixed(2)}</span>
          <span className="font-semibold" style={{ color: "var(--pw-success-text)" }}>
            &euro;{bet.payout.toFixed(2)}
          </span>
        </div>
      </div>

      {/* Items */}
      <div className="px-3 py-1 divide-y" style={{ borderColor: "var(--pw-border)" }}>
        {bet.items.map((prop) => (
          <CompactPropRow key={`${prop.playerId}-${prop.statKey}`} prop={prop} />
        ))}
      </div>
    </div>
  );
}

const MainContent: React.FC = () => {
  const [liveGames, setLiveGames] = useState<Game[]>([]);
  const [upcomingGames, setUpcomingGames] = useState<Game[]>([]);
  const [topProps, setTopProps] = useState<TopProp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingProps, setLoadingProps] = useState(true);
  const navigate = useNavigate();
  const { activeBets, setSweatOpen, hasLiveGames } = useSweatStation();

  useEffect(() => {
    const fetchData = async () => {
      try {
        const liveRes = await fetch('http://localhost:8082/live-scoreboard');
        let gamesData: Game[] = [];
        if (liveRes.ok) {
          const liveJson = await liveRes.json();
          gamesData = liveJson.games || [];
        }

        const isLive = (game: Game) => {
          if (game.game_status_id) {
            return game.game_status_id === 2;
          }
          const status = (game.status || '').toLowerCase();
          const liveKeywords = ['q1', 'q2', 'q3', 'q4', 'ot', 'half'];
          const hasLiveKeyword = liveKeywords.some(k => status.includes(k));
          const isFinished = status.includes('final');
          return hasLiveKeyword && !isFinished;
        };

        const live: Game[] = [];
        const upcoming: Game[] = [];

        const isFinished = (game: Game) => {
          if (game.game_status_id) return game.game_status_id === 3;
          return (game.status || '').toLowerCase().includes('final');
        };

        gamesData.forEach(g => {
          if (isLive(g)) {
            live.push(g);
          } else if (!isFinished(g)) {
            upcoming.push(g);
          }
        });

        setLiveGames(live);
        setUpcomingGames(upcoming);
      } catch (error) {
        console.error('Error fetching games:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 10000);

    const fetchTopProps = async () => {
      try {
        const res = await fetch('http://localhost:8082/props/analysis?lookback=10');
        if (res.ok) {
          const data = await res.json();
          const filtered = data.filter((p: TopProp) => p.total_games > 0 && p.hit_rate >= 0.7);
          setTopProps(filtered.slice(0, 10));
        }
      } catch (err) {
        console.error('Error fetching top props:', err);
      } finally {
        setLoadingProps(false);
      }
    };
    fetchTopProps();

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-8 space-y-8">
      {/* Live Games Section */}
      {liveGames.length > 0 && (
        <div>
          <div className="flex items-center gap-3 mb-4">
            <h3 className="text-2xl font-bold" style={{ color: "var(--pw-text)" }}>Jogos ao Vivo</h3>
            <span
              className="px-3 py-1 rounded-full text-sm font-medium animate-pulse"
              style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
            >
              LIVE
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {liveGames.map((game) => (
              <motion.div
                key={game.id}
                onClick={() => navigate(`/game/${game.id}`)}
                className="rounded-xl border cursor-pointer overflow-hidden"
                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                whileHover={{ scale: 1.02, boxShadow: "0 4px 16px rgba(0,0,0,0.15)" }}
                transition={{ type: "tween", duration: 0.15 }}
              >
                {/* Period / Clock bar */}
                <div className="bg-red-600 text-white text-center py-1.5 text-sm font-bold tracking-wide">
                  {game.status}
                </div>

                <div className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3 flex-1">
                      {game.visitor_team_image ? (
                        <img src={game.visitor_team_image} alt={game.visitor_team} className="w-10 h-10 object-contain" />
                      ) : (
                        <div className="w-10 h-10 rounded-full" style={{ backgroundColor: "var(--pw-surface-alt)" }} />
                      )}
                      <span className="font-semibold text-sm truncate" style={{ color: "var(--pw-text)" }}>{game.visitor_team}</span>
                    </div>
                    <span className="text-2xl font-bold min-w-[40px] text-right" style={{ color: "var(--pw-text)" }}>
                      {game.visitor_score ?? '-'}
                    </span>
                  </div>

                  <div className="my-3" style={{ borderTop: "1px solid var(--pw-border)" }}></div>

                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3 flex-1">
                      {game.home_team_image ? (
                        <img src={game.home_team_image} alt={game.home_team} className="w-10 h-10 object-contain" />
                      ) : (
                        <div className="w-10 h-10 rounded-full" style={{ backgroundColor: "var(--pw-surface-alt)" }} />
                      )}
                      <span className="font-semibold text-sm truncate" style={{ color: "var(--pw-text)" }}>{game.home_team}</span>
                    </div>
                    <span className="text-2xl font-bold min-w-[40px] text-right" style={{ color: "var(--pw-text)" }}>
                      {game.home_score ?? '-'}
                    </span>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* Sweat Station Section */}
      {activeBets.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <FiActivity className="w-5 h-5" style={{ color: "var(--pw-accent)" }} />
              <h3 className="text-2xl font-bold" style={{ color: "var(--pw-text)" }}>Sweat Station</h3>
              {hasLiveGames && (
                <span
                  className="px-3 py-1 rounded-full text-sm font-medium animate-pulse"
                  style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
                >
                  LIVE
                </span>
              )}
            </div>
            <motion.button
              onClick={() => setSweatOpen(true)}
              className="text-sm font-medium cursor-pointer"
              style={{ color: "var(--pw-accent)" }}
              whileHover={{ x: 4 }}
              transition={{ type: "tween", duration: 0.15 }}
            >
              Ver detalhes &rsaquo;
            </motion.button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {activeBets.slice(0, 4).map((bet) => (
              <SweatCompactBetCard key={bet.betId} bet={bet} />
            ))}
          </div>
        </div>
      )}

      {/* Upcoming Games Section */}
      <div>
        <h3 className="text-2xl font-bold mb-4" style={{ color: "var(--pw-text)" }}>Proximos Jogos</h3>
        {loading ? (
          <p style={{ color: "var(--pw-text-muted)" }}>Carregando jogos...</p>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {upcomingGames.map((game) => (
              <GameCard
                key={game.id}
                game={game}
                compact={true}
                onClick={() => {
                  if (game.game_status_id && game.game_status_id >= 2) {
                    navigate(`/game/${game.id}`);
                  } else {
                    const targetDate = (game as any).realDate || new Date(game.game_date);
                    const dateStr = targetDate.toLocaleDateString('en-CA');
                    navigate(`/games?date=${dateStr}`);
                  }
                }}
              />
            ))}
            {upcomingGames.length === 0 && !loading && (
              <p className="col-span-full" style={{ color: "var(--pw-text-muted)" }}>Nenhum jogo agendado para breve.</p>
            )}
          </div>
        )}
      </div>

      {/* Top Props Section */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-2xl font-bold" style={{ color: "var(--pw-text)" }}>Top Props</h3>
          <motion.button
            onClick={() => navigate('/props-analysis')}
            className="text-sm font-medium cursor-pointer"
            style={{ color: "var(--pw-accent)" }}
            whileHover={{ x: 4 }}
            transition={{ type: "tween", duration: 0.15 }}
          >
            Ver todas &rsaquo;
          </motion.button>
        </div>
        {loadingProps ? (
          <p style={{ color: "var(--pw-text-muted)" }}>A carregar props...</p>
        ) : topProps.length === 0 ? (
          <p style={{ color: "var(--pw-text-muted)" }}>Nenhuma prop com dados suficientes.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
            {topProps.map((prop, idx) => (
              <motion.div
                key={`${prop.player_id}-${prop.stat_label}-${idx}`}
                onClick={() => navigate(`/player/${prop.player_id}?stat=${encodeURIComponent(prop.stat_label)}`)}
                className="p-4 rounded-xl border cursor-pointer"
                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                whileHover={{ y: -4, boxShadow: "var(--pw-glow-accent)" }}
                transition={{ type: "tween", duration: 0.15 }}
              >
                <div className="flex items-center gap-3 mb-3">
                  <motion.img
                    src={prop.player_image || "https://via.placeholder.com/40"}
                    alt={prop.player_name}
                    className="w-10 h-10 rounded-full object-cover"
                    whileHover={{ scale: 1.1 }}
                    transition={{ type: "tween", duration: 0.15 }}
                  />
                  <div className="flex-1 min-w-0">
                    <p className="font-bold text-sm truncate" style={{ color: "var(--pw-text)" }}>{prop.player_name}</p>
                    <div className="flex items-center gap-1 text-xs" style={{ color: "var(--pw-text-muted)" }}>
                      {prop.team_image && (
                        <img src={prop.team_image} alt={prop.team_name} className="w-3 h-3" />
                      )}
                      <span className="truncate">{prop.team_name}</span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center justify-between mb-2">
                  <span
                    className="px-2 py-0.5 rounded text-xs font-medium"
                    style={{ backgroundColor: "var(--pw-blue-soft)", color: "var(--pw-blue-text)" }}
                  >
                    {prop.stat_label}
                  </span>
                  <span className="text-lg font-bold" style={{ color: "var(--pw-green-text)" }}>
                    {(prop.hit_rate * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="w-full rounded-full h-1.5 mb-2" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
                  <div
                    className="h-1.5 rounded-full"
                    style={{ width: `${prop.hit_rate * 100}%`, backgroundColor: "var(--pw-success)" }}
                  ></div>
                </div>
                <div className="flex justify-between text-xs" style={{ color: "var(--pw-text-muted)" }}>
                  <span>Line: {prop.line}</span>
                  <span>Avg: {prop.player_avg}</span>
                  <span>{prop.hits}/{prop.total_games}</span>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default MainContent;
