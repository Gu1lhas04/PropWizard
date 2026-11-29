import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { FiActivity, FiClock, FiZap } from "react-icons/fi";
import { GameCard } from "@/components/games/GameCard";
import { useSweatStation, type SweatBet, type SweatBetProp } from "@/context/SweatStationContext";
import { useUser } from "@/context/UserContext";

interface Game {
  id: number;
  nba_game_id: string;
  game_date: string;
  home_team: string;
  home_team_tricode?: string;
  visitor_team: string;
  visitor_team_tricode?: string;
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
  game_date: string | null;
  game_datetime: string | null;
}

// ── Sweat Station bet cards ───────────────────────────────────────────────

function CompactPropRow({ prop, isLast }: { prop: SweatBetProp; isLast: boolean }) {
  const isOver = prop.selection === "OVER";
  const progressPct = Math.min(prop.progress * 100, 100);
  const isLive = prop.gameStatus === 2;
  const isFinal = prop.gameStatus === 3;
  const isVoid = prop.result === "VOID";
  const isWon = prop.result === "WON";
  const isLost = prop.result === "LOST";

  const accentColor = isFinal
    ? isWon ? "#22c55e" : isVoid ? "#6b7280" : "#ef4444"
    : isLive ? "#f97316" : "#6366f1";

  return (
    <div
      className="relative flex gap-3 px-4 py-3"
      style={{ borderBottom: isLast ? "none" : "1px solid var(--pw-border)" }}
    >
      {/* Left accent strip */}
      <div
        className="absolute left-0 top-3 bottom-3 w-0.5 rounded-full"
        style={{ backgroundColor: accentColor }}
      />

      {/* Player photo */}
      <div className="shrink-0">
        <div
          className="w-11 h-11 rounded-xl overflow-hidden"
          style={{ boxShadow: `0 0 0 2px ${accentColor}`, backgroundColor: "var(--pw-surface-alt)" }}
        >
          <img
            src={prop.playerImage || "https://cdn.nba.com/headshots/nba/latest/1040x760/fallback.png"}
            alt={prop.playerName}
            className="w-full h-full object-cover"
          />
        </div>
      </div>

      {/* Centre: name + stat + progress */}
      <div className="flex-1 min-w-0">
        {/* Name + status chip */}
        <div className="flex items-center gap-1.5 mb-1.5">
          <span className="font-bold text-sm leading-none truncate" style={{ color: "var(--pw-text)" }}>
            {prop.playerName}
          </span>
          {isLive && (
            <span className="shrink-0 text-[9px] font-black px-1.5 py-0.5 rounded-full animate-pulse"
              style={{ background: "#f9731620", color: "#f97316" }}>
              Q{prop.period}
            </span>
          )}
          {isFinal && !isVoid && (
            <span className="shrink-0 text-[10px] font-black px-2 py-0.5 rounded-full"
              style={{
                background: isWon ? "#22c55e22" : "#ef444422",
                color: isWon ? "#22c55e" : "#ef4444",
                border: `1px solid ${isWon ? "#22c55e40" : "#ef444440"}`,
              }}>
              {isWon ? "✓ W" : "✗ L"}
            </span>
          )}
          {isVoid && (
            <span className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded-full"
              style={{ background: "var(--pw-surface-alt)", color: "var(--pw-text-muted)", border: "1px solid var(--pw-border)" }}>
              DNP
            </span>
          )}
        </div>

        {/* Stat + selection badges */}
        <div className="flex items-center gap-1.5 mb-1.5">
          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md"
            style={{ background: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" }}>
            {prop.statLabel}
          </span>
          <span className="text-[11px] font-black px-2 py-0.5 rounded-md"
            style={{ background: isOver ? "#22c55e18" : "#ef444418", color: isOver ? "#22c55e" : "#ef4444" }}>
            {isOver ? "OVER" : "UNDER"} {prop.line}
          </span>
        </div>

        {/* Progress bar — live */}
        {isLive && (
          <div>
            <div className="relative w-full h-1.5 rounded-full overflow-hidden"
              style={{ background: "var(--pw-progress-bg)" }}>
              <div
                className="absolute inset-y-0 left-0 rounded-full transition-all duration-700"
                style={{
                  width: `${progressPct}%`,
                  background: prop.onPace ? "linear-gradient(90deg,#16a34a,#22c55e)" : "linear-gradient(90deg,#d97706,#f59e0b)",
                }}
              />
            </div>
            <div className="flex justify-between mt-0.5">
              <span className="text-[9px] font-bold" style={{ color: prop.onPace ? "#22c55e" : "#f59e0b" }}>
                {prop.onPace ? "✓ On Pace" : "⚠ Behind"}
              </span>
              <span className="text-[9px]" style={{ color: "var(--pw-text-muted)" }}>
                Proj <strong>{prop.projectedValue.toFixed(1)}</strong>
              </span>
            </div>
          </div>
        )}

        {/* Scheduled time */}
        {prop.gameStatus === 1 && prop.gameDate && (
          <div className="flex items-center gap-1 text-[9px]" style={{ color: "var(--pw-text-muted)" }}>
            <FiClock className="w-2.5 h-2.5 shrink-0" />
            {new Date(prop.gameDate).toLocaleString("pt-PT", { weekday: "short", hour: "2-digit", minute: "2-digit" })}
          </div>
        )}
      </div>

      {/* Right: VS matchup + current score */}
      <div className="shrink-0 flex flex-col items-center justify-center gap-1 min-w-[64px]">
        {/* Team logos */}
        <div className="flex items-center gap-1.5">
          {prop.teamImage ? (
            <img src={prop.teamImage} alt={prop.teamAbbr} className="w-10 h-10 object-contain" />
          ) : (
            <div className="w-7 h-7 rounded-full flex items-center justify-center text-[9px] font-bold"
              style={{ background: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
              {prop.teamAbbr?.slice(0, 3)}
            </div>
          )}
          <span className="text-[9px] font-black" style={{ color: "var(--pw-text-muted)" }}>VS</span>
          {prop.opponentImage ? (
            <img src={prop.opponentImage} alt={prop.opponent} className="w-10 h-10 object-contain" />
          ) : (
            <div className="w-7 h-7 rounded-full flex items-center justify-center text-[9px] font-bold"
              style={{ background: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
              {prop.opponent?.slice(0, 3)}
            </div>
          )}
        </div>

        {/* Current value — live or final */}
        {(isLive || isFinal) && (
          <div className="flex items-baseline gap-0.5 mt-0.5">
            <span className="text-lg font-black tabular-nums leading-none"
              style={{ color: isWon ? "#22c55e" : isLost ? "#ef4444" : isLive ? "#f97316" : "var(--pw-text)" }}>
              {prop.currentValue}
            </span>
            <span className="text-[10px] font-semibold" style={{ color: "var(--pw-text-muted)" }}>
              /{prop.line}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

function SweatCompactBetCard({ bet }: { bet: SweatBet }) {
  const isParlay = bet.items.length > 1;
  const hasLive = bet.items.some((i) => i.gameStatus === 2);
  const allDone = bet.items.every((i) => i.result !== null);
  const allWon = allDone && bet.items.every((i) => i.result === "WON" || i.result === "VOID");
  const anyLost = bet.items.some((i) => i.result === "LOST");

  const cardStyle = hasLive
    ? { border: "1px solid #f9731640", glow: "0 0 20px #f9731618", headerBg: "#f9731608" }
    : allWon
    ? { border: "1px solid #22c55e40", glow: "0 4px 24px #22c55e18", headerBg: "#22c55e08" }
    : anyLost
    ? { border: "1px solid #ef444430", glow: "none", headerBg: "#ef444408" }
    : { border: "1px solid var(--pw-border)", glow: "none", headerBg: "var(--pw-surface-alt)" };

  return (
    <div
      className="rounded-2xl overflow-hidden"
      style={{
        backgroundColor: "var(--pw-surface)",
        border: cardStyle.border,
        boxShadow: cardStyle.glow,
      }}
    >
      {/* ── Header ── */}
      <div
        className="px-4 py-3 flex items-center justify-between"
        style={{ background: cardStyle.headerBg, borderBottom: cardStyle.border }}
      >
        <div className="flex items-center gap-2">
          <span className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--pw-text)" }}>
            {isParlay ? `Combinada ×${bet.items.length}` : "Simples"}
          </span>
          {hasLive && (
            <span className="text-[9px] font-black px-2 py-0.5 rounded-full uppercase animate-pulse"
              style={{ background: "#f9731622", color: "#f97316", border: "1px solid #f9731640" }}>
              🔴 LIVE
            </span>
          )}
          {allWon && (
            <span className="text-[9px] font-black px-2 py-0.5 rounded-full uppercase"
              style={{ background: "#22c55e22", color: "#22c55e", border: "1px solid #22c55e40" }}>
              🏆 GANHOU
            </span>
          )}
          {anyLost && !hasLive && (
            <span className="text-[9px] font-black px-2 py-0.5 rounded-full uppercase"
              style={{ background: "#ef444422", color: "#ef4444", border: "1px solid #ef444440" }}>
              PERDEU
            </span>
          )}
        </div>

        {/* Wager / Payout */}
        <div className="flex items-center gap-2">
          <div className="text-right">
            <div className="text-[10px]" style={{ color: "var(--pw-text-muted)" }}>apostado</div>
            <div className="text-xs font-bold" style={{ color: "var(--pw-text)" }}>€{bet.wager.toFixed(2)}</div>
          </div>
          <div className="w-px h-6" style={{ background: "var(--pw-border)" }} />
          <div className="text-right">
            <div className="text-[10px]" style={{ color: "var(--pw-text-muted)" }}>ganhar</div>
            <div className="text-xs font-black"
              style={{ color: allWon ? "#22c55e" : anyLost ? "var(--pw-text-muted)" : "#6366f1" }}>
              €{bet.payout.toFixed(2)}
            </div>
          </div>
        </div>
      </div>

      {/* ── Prop rows ── */}
      <div>
        {bet.items.map((prop, i) => (
          <CompactPropRow
            key={`${prop.playerId}-${prop.statKey}`}
            prop={prop}
            isLast={i === bet.items.length - 1}
          />
        ))}
      </div>
    </div>
  );
}

// ── Converte status do jogo ("7:30 pm ET" ou "SCHEDULED:...") para hora local ─
function formatLocalTime(status: string, gameDateStr: string): string {
  if (!status) return "";

  // Formato do live scoreboard: "SCHEDULED:2026-03-29T00:30:00Z"
  if (status.startsWith("SCHEDULED:")) {
    return new Date(status.replace("SCHEDULED:", "")).toLocaleTimeString("pt-PT", {
      hour: "2-digit", minute: "2-digit",
    });
  }

  // Formato da DB: "7:30 pm ET" ou "10:00 pm ET"
  const match = status.match(/^(\d{1,2}):(\d{2})\s*(am|pm)\s*ET$/i);
  if (match) {
    let h = parseInt(match[1]);
    const m = parseInt(match[2]);
    const ampm = match[3].toLowerCase();
    if (ampm === "pm" && h !== 12) h += 12;
    if (ampm === "am" && h === 12) h = 0;

    // Determinar offset ET: EDT (UTC-4) de Março a Novembro, EST (UTC-5) resto
    const dateOnly = String(gameDateStr).split("T")[0];
    const month = parseInt(dateOnly.split("-")[1]);
    const etOffset = month >= 3 && month <= 11 ? 4 : 5;

    // Construir data UTC
    const [year, mo, day] = dateOnly.split("-").map(Number);
    let utcH = h + etOffset;
    let utcDay = day;
    if (utcH >= 24) { utcH -= 24; utcDay += 1; }

    const utcDate = new Date(Date.UTC(year, mo - 1, utcDay, utcH, m));
    return utcDate.toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit" });
  }

  return status;
}

// ── Section label ────────────────────────────────────────────────────────────
function SectionLabel({ label, live }: { label: string; live?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="w-1 h-5 rounded-full" style={{ background: "var(--pw-accent)" }} />
      <span className="text-xs font-black uppercase tracking-widest" style={{ color: "var(--pw-text-muted)" }}>
        {label}
      </span>
      {live && (
        <span
          className="text-[10px] font-black uppercase px-2 py-0.5 rounded-full animate-pulse"
          style={{ background: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
        >
          live
        </span>
      )}
    </div>
  );
}

const MainContent: React.FC = () => {
  const [liveGames, setLiveGames] = useState<Game[]>([]);
  const [upcomingGames, setUpcomingGames] = useState<Game[]>([]);
  const [topProps, setTopProps] = useState<TopProp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingProps, setLoadingProps] = useState(true);
  const [propsDateFilter, setPropsDateFilter] = useState<"soon" | "all">("soon");
  const [minOdds, setMinOdds] = useState<number>(0);
  const navigate = useNavigate();
  const { activeBets, setSweatOpen, hasLiveGames } = useSweatStation();
  const { isPremium } = useUser();

  useEffect(() => {
    const isLiveGame = (game: Game) => {
      if (game.game_status_id) return game.game_status_id === 2;
      const s = (game.status || '').toLowerCase();
      return ['q1', 'q2', 'q3', 'q4', 'ot', 'half'].some(k => s.includes(k)) && !s.includes('final');
    };

    const isFinishedGame = (game: Game) => {
      if (game.game_status_id) return game.game_status_id === 3;
      return (game.status || '').toLowerCase().includes('final');
    };

    // Upcoming games from DB — fetched once on mount
    const fetchUpcoming = async (liveIds: Set<string>) => {
      try {
        const res = await fetch(`${API_URL}/games/`);
        if (!res.ok) return;
        const all: Game[] = await res.json();
        const now = Date.now();
        const in24h = now + 24 * 60 * 60 * 1000;
        setUpcomingGames(
          all.filter(g => {
            if (isFinishedGame(g) || liveIds.has(g.nba_game_id)) return false;
            const t = new Date(g.game_date).getTime();
            return t >= now && t <= in24h;
          })
        );
      } catch (error) {
        console.error('Error fetching upcoming games:', error);
      } finally {
        setLoading(false);
      }
    };

    // Fetch live scores from NBA Live API (real-time, today only)
    const fetchLive = async () => {
      try {
        const res = await fetch(`${API_URL}/live-scoreboard`);
        if (!res.ok) return;
        const json = await res.json();
        const games: Game[] = json.games || [];
        const live = games.filter(isLiveGame);
        setLiveGames(live);
        return new Set(live.map(g => g.nba_game_id));
      } catch (error) {
        console.error('Error fetching live scoreboard:', error);
        return new Set<string>();
      }
    };

    // Initial load: fetch live first, then upcoming with live IDs for dedup
    fetchLive().then(liveIds => fetchUpcoming(liveIds ?? new Set()));

    const interval = setInterval(fetchLive, 10000);

    const fetchTopProps = async () => {
      try {
        const res = await fetch(`${API_URL}/props/analysis?lookback=10`, {
          credentials: "include",
        });
        if (res.ok) {
          const data = await res.json();
          if (!Array.isArray(data)) return;
          // Store all qualifying props — date/slice filtering happens at render time
          const filtered = data.filter((p: TopProp) =>
            p.total_games > 0 &&
            p.hit_rate >= 0.7 &&
            p.game_datetime != null
          );
          const lowPriority = new Set(["BLK", "STL"]);
          const primary = filtered.filter((p: TopProp) => !lowPriority.has(p.stat_label));
          const secondary = filtered.filter((p: TopProp) => lowPriority.has(p.stat_label));
          setTopProps([...primary, ...secondary]);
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

  const in24h = Date.now() + 24 * 60 * 60 * 1000;
  const visibleProps = topProps.filter((p) => {
    if (propsDateFilter === "soon") {
      if (!p.game_datetime) return false;
      if (new Date(p.game_datetime).getTime() > in24h) return false;
    }
    if (minOdds > 0 && (p.over_odds == null || p.over_odds < minOdds)) return false;
    return true;
  }).slice(0, 10);

  return (
    <div className="px-6 py-5 space-y-5" style={{ backgroundColor: "var(--pw-bg)" }}>

      {/* ── LIVE STRIP ─────────────────────────────────────────────────────── */}
      {liveGames.length > 0 && (
        <div
          className="rounded-2xl px-4 pt-3 pb-4"
          style={{
            background: "linear-gradient(135deg, rgba(239,68,68,0.06) 0%, transparent 80%)",
            border: "1px solid rgba(239,68,68,0.18)",
          }}
        >
          <SectionLabel label="Ao Vivo Agora" live />
          <div className="flex flex-wrap gap-2 mt-3">
            {liveGames.map((game) => (
              <motion.div
                key={game.id}
                onClick={() => navigate(`/game/${game.id}?s=${game.game_status_id ?? 2}`)}
                className="inline-flex items-center rounded-xl cursor-pointer px-4 py-2.5 gap-3"
                style={{ backgroundColor: "var(--pw-surface)", border: "1px solid var(--pw-border)" }}
                whileHover={{ scale: 1.01, boxShadow: "0 2px 12px rgba(0,0,0,0.12)" }}
                transition={{ type: "tween", duration: 0.15 }}
              >
                <div className="flex items-center gap-2">
                  <span className="text-xl font-bold tabular-nums w-7 text-right" style={{ color: "var(--pw-text)" }}>
                    {game.visitor_score ?? '-'}
                  </span>
                  {game.visitor_team_image
                    ? <img src={game.visitor_team_image} alt={game.visitor_team} className="w-10 h-10 object-contain" />
                    : <div className="w-10 h-10 rounded-full" style={{ backgroundColor: "var(--pw-surface-alt)" }} />}
                  <span className="text-xs font-bold tracking-wide" style={{ color: "var(--pw-text-muted)" }}>
                    {game.visitor_team_tricode || game.visitor_team.slice(0, 3).toUpperCase()}
                  </span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
                  <span className="text-xs font-bold tabular-nums" style={{ color: "var(--pw-text)" }}>{game.status}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold tracking-wide" style={{ color: "var(--pw-text-muted)" }}>
                    {game.home_team_tricode || game.home_team.slice(0, 3).toUpperCase()}
                  </span>
                  {game.home_team_image
                    ? <img src={game.home_team_image} alt={game.home_team} className="w-10 h-10 object-contain" />
                    : <div className="w-10 h-10 rounded-full" style={{ backgroundColor: "var(--pw-surface-alt)" }} />}
                  <span className="text-xl font-bold tabular-nums w-7" style={{ color: "var(--pw-text)" }}>
                    {game.home_score ?? '-'}
                  </span>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* ── MAIN GRID: conteúdo principal + sidebar ─────────────────────── */}
      <div className="grid grid-cols-1 xl:grid-cols-[1fr_260px] gap-5 items-start">

        {/* LEFT: Sweat Station + Top Props */}
        <div className="space-y-5 min-w-0">

          {/* Sweat Station */}
          {activeBets.length > 0 && (
            <section>
              <div className="flex items-center justify-between mb-3">
                <SectionLabel label="Sweat Station" live={hasLiveGames} />
                <motion.button
                  onClick={() => setSweatOpen(true)}
                  className="text-xs font-semibold cursor-pointer"
                  style={{ color: "var(--pw-accent)" }}
                  whileHover={{ x: 3 }}
                  transition={{ type: "tween", duration: 0.12 }}
                >
                  Ver detalhes →
                </motion.button>
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                {activeBets.slice(0, 4).map((bet) => (
                  <SweatCompactBetCard key={bet.betId} bet={bet} />
                ))}
              </div>
            </section>
          )}

          {/* Top Props */}
          <section>
            <div className="flex flex-wrap items-center gap-2 mb-3">
              <SectionLabel label="Top Props" />
              <div className="ml-auto flex items-center gap-2 flex-wrap">
                {/* Date filter */}
                <div className="flex rounded-lg overflow-hidden text-[11px] font-bold" style={{ border: "1px solid var(--pw-border)" }}>
                  {(["soon", "all"] as const).map((opt) => (
                    <button
                      key={opt}
                      onClick={() => setPropsDateFilter(opt)}
                      className="px-2.5 py-1 transition-colors cursor-pointer"
                      style={propsDateFilter === opt
                        ? { backgroundColor: "var(--pw-accent)", color: "#fff" }
                        : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" }}
                    >
                      {opt === "soon" ? "24h" : "Todos"}
                    </button>
                  ))}
                </div>
                {/* Min odds */}
                <div className="flex rounded-lg overflow-hidden text-[11px] font-bold" style={{ border: "1px solid var(--pw-border)" }}>
                  {([0, 1.5, 1.8, 2.0, 2.5] as const).map((val) => (
                    <button
                      key={val}
                      onClick={() => setMinOdds(val)}
                      className="px-2.5 py-1 transition-colors cursor-pointer"
                      style={minOdds === val
                        ? { backgroundColor: "var(--pw-accent)", color: "#fff" }
                        : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" }}
                    >
                      {val === 0 ? "Any" : `${val}+`}
                    </button>
                  ))}
                </div>
                <motion.button
                  onClick={() => navigate('/props-analysis')}
                  className="text-xs font-semibold cursor-pointer"
                  style={{ color: "var(--pw-accent)" }}
                  whileHover={{ x: 3 }}
                  transition={{ type: "tween", duration: 0.12 }}
                >
                  Ver todas →
                </motion.button>
              </div>
            </div>

            {loadingProps ? (
              <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>A carregar props...</p>
            ) : !isPremium ? (
              <div
                className="rounded-xl border p-6 flex items-center gap-4"
                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
              >
                <div className="rounded-full p-2.5 shrink-0" style={{ backgroundColor: "var(--pw-accent-subtle)" }}>
                  <FiZap size={18} style={{ color: "var(--pw-accent)" }} />
                </div>
                <div className="flex-1">
                  <p className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>Top Props é Premium</p>
                  <p className="text-xs mt-0.5" style={{ color: "var(--pw-text-muted)" }}>Acede às melhores props do dia com análise de hit rate.</p>
                </div>
                <button
                  onClick={() => navigate("/premium")}
                  className="shrink-0 px-4 py-2 rounded-lg text-xs font-semibold hover:opacity-80 transition-opacity"
                  style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
                >
                  Ver planos
                </button>
              </div>
            ) : visibleProps.length === 0 ? (
              <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>Nenhuma prop corresponde aos filtros.</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
                {visibleProps.map((prop, idx) => (
                  <motion.div
                    key={`${prop.player_id}-${prop.stat_label}-${idx}`}
                    onClick={() => navigate(`/player/${prop.player_id}?stat=${encodeURIComponent(prop.stat_label)}`)}
                    className="p-4 rounded-xl border cursor-pointer"
                    style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                    whileHover={{ y: -3, boxShadow: "var(--pw-glow-accent)" }}
                    transition={{ type: "tween", duration: 0.15 }}
                  >
                    <div className="flex items-center gap-3 mb-3">
                      <img
                        src={prop.player_image || "https://cdn.nba.com/headshots/nba/latest/1040x760/fallback.png"}
                        alt={prop.player_name}
                        className="w-10 h-10 rounded-full object-cover shrink-0"
                      />
                      <div className="flex-1 min-w-0">
                        <p className="font-bold text-sm truncate" style={{ color: "var(--pw-text)" }}>{prop.player_name}</p>
                        <div className="flex items-center gap-1 text-xs" style={{ color: "var(--pw-text-muted)" }}>
                          {prop.team_image && <img src={prop.team_image} alt={prop.team_name} className="w-3 h-3" />}
                          <span className="truncate">{prop.team_name}</span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-1.5">
                        <span className="px-2 py-0.5 rounded text-[11px] font-semibold"
                          style={{ backgroundColor: "var(--pw-blue-soft)", color: "var(--pw-blue-text)" }}>
                          {prop.stat_label}
                        </span>
                        {prop.over_odds != null && (
                          <span className="px-2 py-0.5 rounded text-[11px] font-bold"
                            style={{ backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" }}>
                            @{prop.over_odds.toFixed(2)}
                          </span>
                        )}
                      </div>
                      <span className="text-lg font-black" style={{ color: "var(--pw-green-text)" }}>
                        {(prop.hit_rate * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="w-full rounded-full h-1 mb-2" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
                      <div className="h-1 rounded-full" style={{ width: `${prop.hit_rate * 100}%`, backgroundColor: "var(--pw-success)" }} />
                    </div>
                    <div className="flex justify-between text-[11px]" style={{ color: "var(--pw-text-muted)" }}>
                      <span>Line {prop.line}</span>
                      <span>Média {prop.player_avg}</span>
                      <span>{prop.hits}/{prop.total_games}</span>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* RIGHT SIDEBAR: Próximos Jogos */}
        <aside className="space-y-3">
          <SectionLabel label="Próximos Jogos" />
          {loading ? (
            <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>A carregar...</p>
          ) : upcomingGames.length === 0 ? (
            <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>Sem jogos nas próximas 24h.</p>
          ) : (
            <div className="space-y-2">
              {upcomingGames.map((game) => {
                const gameTime = formatLocalTime(game.status, game.game_date);
                return (
                  <motion.div
                    key={game.id}
                    onClick={() => {
                      if (game.game_status_id && game.game_status_id >= 2) {
                        navigate(`/game/${game.id}?s=${game.game_status_id}`);
                      } else {
                        const targetDate = (game as any).realDate || new Date(game.game_date);
                        navigate(`/games?date=${targetDate.toLocaleDateString("en-CA")}`);
                      }
                    }}
                    className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer"
                    style={{ backgroundColor: "var(--pw-surface)", border: "1px solid var(--pw-border)" }}
                    whileHover={{ x: 3 }}
                    transition={{ type: "tween", duration: 0.12 }}
                  >
                    {/* Away logo */}
                    {game.visitor_team_image
                      ? <img src={game.visitor_team_image} alt={game.visitor_team} className="w-10 h-10 object-contain shrink-0" />
                      : <div className="w-10 h-10 rounded-full shrink-0" style={{ backgroundColor: "var(--pw-surface-alt)" }} />}

                    <div className="flex-1 min-w-0 text-center">
                      <div className="text-sm font-black tabular-nums" style={{ color: "var(--pw-text)" }}>
                        {gameTime}
                      </div>
                      <div className="text-xs mt-0.5" style={{ color: "var(--pw-text-muted)" }}>vs</div>
                    </div>

                    {/* Home logo */}
                    {game.home_team_image
                      ? <img src={game.home_team_image} alt={game.home_team} className="w-10 h-10 object-contain shrink-0" />
                      : <div className="w-10 h-10 rounded-full shrink-0" style={{ backgroundColor: "var(--pw-surface-alt)" }} />}
                  </motion.div>
                );
              })}
            </div>
          )}
        </aside>

      </div>
    </div>
  );
};

export default MainContent;
