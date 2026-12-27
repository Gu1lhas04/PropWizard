import { useBlowoutRisk } from "../../api/queries";
import { formatGameStatus, teamNickname } from "../../lib/gameStatus";

interface Game {
  id: number;
  nba_game_id: string;
  game_date: string;
  status: string;
  home_team: string;
  home_team_image: string | null;
  home_score: number | null;
  visitor_team: string;
  visitor_team_image: string | null;
  visitor_score: number | null;
}

function Logo({ src, name, dim }: { src: string | null; name: string; dim: boolean }) {
  return src ? (
    <img src={src} alt={name} className={`w-7 h-7 md:w-8 md:h-8 object-contain shrink-0 ${dim ? "opacity-50" : ""}`} />
  ) : (
    <span className="w-7 h-7 md:w-8 md:h-8 rounded-full shrink-0 flex items-center justify-center text-[10px] font-bold"
          style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
      {name.slice(0, 3).toUpperCase()}
    </span>
  );
}

/** Risco de goleada só quando conta (médio ou alto), para não encher a linha. */
function BlowoutChip({ gameId }: { gameId: number }) {
  const { data } = useBlowoutRisk(gameId);
  if (!data || data.risk_label === "BAIXO") return null;
  const high = data.risk_label === "ALTO";
  return (
    <span className="text-[10px] font-bold px-1.5 rounded mt-0.5 whitespace-nowrap"
          title={`Risco de goleada ${data.risk_label.toLowerCase()}`}
          style={high
            ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }
            : { backgroundColor: "var(--pw-yellow-soft, var(--pw-surface-alt))", color: "var(--pw-yellow-text)" }}>
      Goleada {Math.round(data.blowout_risk_pct)}%
    </span>
  );
}

/** Um jogo numa linha compacta: cabem quase todos os jogos do dia sem scroll. */
export function GameRow<G extends Game>({ game, onClick }: { game: G; onClick: (game: G) => void }) {
  const isFinal = game.status.toLowerCase().includes("final");
  const hasScore = game.visitor_score !== null && game.home_score !== null;
  const visitorWins = isFinal && hasScore && game.visitor_score! > game.home_score!;
  const homeWins = isFinal && hasScore && game.home_score! > game.visitor_score!;
  const live = !isFinal && hasScore;

  const side = (name: string, img: string | null, score: number | null, wins: boolean, home: boolean) => {
    const dim = isFinal && !wins;
    return (
      <div className={`flex items-center gap-2 flex-1 min-w-0 ${home ? "flex-row-reverse text-right" : ""}`}>
        <Logo src={img} name={name} dim={dim} />
        <span className="font-semibold text-sm truncate" style={{ color: dim ? "var(--pw-text-muted)" : "var(--pw-text)" }}>
          {teamNickname(name)}
        </span>
        {score !== null && (
          <span className={`text-lg font-black tabular-nums ${home ? "mr-auto" : "ml-auto"}`}
                style={{ color: wins ? "var(--pw-green-text)" : dim ? "var(--pw-text-muted)" : "var(--pw-text)" }}>
            {score}
          </span>
        )}
      </div>
    );
  };

  return (
    <button
      onClick={() => onClick(game)}
      className="w-full flex items-center gap-2 px-3 py-1.5 md:py-2.5 rounded-xl border text-left transition-colors cursor-pointer"
      style={{ backgroundColor: "var(--pw-surface)", borderColor: live ? "var(--pw-red-text)" : "var(--pw-border)" }}
    >
      {side(game.visitor_team, game.visitor_team_image, game.visitor_score, visitorWins, false)}
      <div className="flex flex-col items-center shrink-0 w-[4.5rem]">
        <span className="text-xs font-bold px-1.5 py-0.5 rounded uppercase"
              style={isFinal
                ? { backgroundColor: "var(--pw-text)", color: "var(--pw-bg)" }
                : live
                  ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }
                  : { color: "var(--pw-text-secondary)" }}>
          {formatGameStatus(game)}
        </span>
        {!isFinal && !live && <BlowoutChip gameId={game.id} />}
      </div>
      {side(game.home_team, game.home_team_image, game.home_score, homeWins, true)}
    </button>
  );
}
