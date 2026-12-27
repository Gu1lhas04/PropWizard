import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { useDefenseVsPosition, useStandings, useTeamDefense } from "../api/queries";
import type { DvpPosition, DvpRow, StandingRow, TeamDefenseRow } from "../api/types";

type Tab = "standings" | "defense" | "dvp";

const TABS: { id: Tab; label: string }[] = [
  { id: "standings", label: "Classificação" },
  { id: "defense", label: "Defesa" },
  { id: "dvp", label: "Por posição" },
];

const POSITIONS: { id: DvpPosition; label: string }[] = [
  { id: "PG", label: "PG" }, { id: "SG", label: "SG" }, { id: "SF", label: "SF" },
  { id: "PF", label: "PF" }, { id: "C", label: "C" },
];

type DvpStat = "pts" | "reb" | "ast" | "fg3m" | "pra" | "stl" | "blk";
const DVP_STATS: { id: DvpStat; label: string }[] = [
  { id: "pts", label: "PTS" }, { id: "reb", label: "REB" }, { id: "ast", label: "AST" },
  { id: "fg3m", label: "3PM" }, { id: "pra", label: "PRA" }, { id: "stl", label: "STL" }, { id: "blk", label: "BLK" },
];

type DefenseStat = "opp_pts" | "opp_reb" | "opp_ast" | "opp_fg3m";
const DEFENSE_STATS: { id: DefenseStat; label: string }[] = [
  { id: "opp_pts", label: "Pontos" }, { id: "opp_reb", label: "Ressaltos" },
  { id: "opp_ast", label: "Assistências" }, { id: "opp_fg3m", label: "Triplos" },
];

// ── Peças comuns ─────────────────────────────────────────────────────────────

function Segmented<T extends string>({ options, value, onChange }: {
  options: { id: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
}) {
  return (
    <div className="inline-flex flex-wrap rounded-lg overflow-hidden border" style={{ borderColor: "var(--pw-border)" }}>
      {options.map((opt) => (
        <motion.button
          key={opt.id}
          onClick={() => onChange(opt.id)}
          className="px-3 py-2 text-sm font-medium cursor-pointer"
          style={value === opt.id
            ? { backgroundColor: "var(--pw-accent)", color: "var(--pw-accent-text)" }
            : { backgroundColor: "var(--pw-surface)", color: "var(--pw-text-secondary)" }}
          whileTap={{ scale: 0.93 }}
          transition={{ type: "tween", duration: 0.1 }}
        >
          {opt.label}
        </motion.button>
      ))}
    </div>
  );
}

/** 1º–5º (mais concede) a verde, 26º–30º a vermelho. */
function RankBadge({ rank, total }: { rank: number; total: number }) {
  const style = rank <= 5
    ? { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" }
    : rank > total - 5
      ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }
      : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" };
  return (
    <span className="inline-block min-w-[2.5rem] text-center text-xs font-bold px-2 py-0.5 rounded-full" style={style}>
      {rank}º
    </span>
  );
}

function TeamCell({ team }: { team: { id: number; name: string; image: string | null } }) {
  const navigate = useNavigate();
  return (
    <button onClick={() => navigate(`/teams/${team.id}`)} className="flex items-center gap-2 text-left cursor-pointer">
      {team.image && <img src={team.image} alt="" className="w-6 h-6 object-contain" />}
      <span className="font-medium" style={{ color: "var(--pw-text)" }}>{team.name}</span>
    </button>
  );
}

function Card({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-xl border overflow-x-auto"
      style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}>
      {children}
    </div>
  );
}

// mobile=false: coluna escondida no telemóvel (as tabelas não cabiam)
function Th({ children, right = false, mobile = true }: { children: React.ReactNode; right?: boolean; mobile?: boolean }) {
  return (
    <th className={`px-2 sm:px-3 py-2 text-xs font-semibold uppercase tracking-wide ${right ? "text-right" : "text-left"} ${mobile ? "" : "hidden sm:table-cell"}`}
      style={{ color: "var(--pw-text-muted)" }}>
      {children}
    </th>
  );
}

function Td({ children, right = false, mobile = true }: { children: React.ReactNode; right?: boolean; mobile?: boolean }) {
  return (
    <td className={`px-2 sm:px-3 py-2 text-sm whitespace-nowrap ${right ? "text-right" : ""} ${mobile ? "" : "hidden sm:table-cell"}`}
      style={{ color: "var(--pw-text-secondary)" }}>
      {children}
    </td>
  );
}

function Status({ loading, error, empty }: { loading: boolean; error: boolean; empty: boolean }) {
  const text = loading ? "A carregar…" : error ? "Não foi possível carregar os rankings." : empty
    ? "Ainda não há jogos desta época na base de dados." : null;
  return text ? <p className="py-10 text-center" style={{ color: "var(--pw-text-muted)" }}>{text}</p> : null;
}

// ── Classificação ────────────────────────────────────────────────────────────

function ConferenceTable({ title, rows }: { title: string; rows: StandingRow[] }) {
  return (
    <Card>
      <h3 className="px-4 pt-4 pb-2 font-bold" style={{ color: "var(--pw-text)" }}>{title}</h3>
      <table className="w-full">
        <thead>
          <tr><Th>#</Th><Th>Equipa</Th><Th right>V</Th><Th right>D</Th><Th right>%</Th><Th right mobile={false}>JA</Th>
            <Th right mobile={false}>Casa</Th><Th right mobile={false}>Fora</Th><Th right mobile={false}>Últ. 10</Th><Th right>Seq.</Th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.team.id} className="border-t" style={{ borderColor: "var(--pw-border)" }}>
              <Td>{r.rank}</Td>
              <Td><TeamCell team={r.team} /></Td>
              <Td right>{r.wins}</Td>
              <Td right>{r.losses}</Td>
              <Td right>{r.pct.toFixed(3).replace(/^0/, "")}</Td>
              <Td right mobile={false}>{r.games_behind === 0 ? "-" : r.games_behind.toFixed(1)}</Td>
              <Td right mobile={false}>{r.home}</Td>
              <Td right mobile={false}>{r.away}</Td>
              <Td right mobile={false}>{r.last10}</Td>
              <Td right>
                <span style={{ color: r.streak.startsWith("W") ? "var(--pw-green-text)" : r.streak.startsWith("L") ? "var(--pw-red-text)" : undefined }}>
                  {r.streak}
                </span>
              </Td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function StandingsTab() {
  const { data, isLoading, isError } = useStandings();
  const empty = !!data && data.east.length + data.west.length === 0;
  if (isLoading || isError || empty) return <Status loading={isLoading} error={isError} empty={empty} />;
  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
      <ConferenceTable title="Conferência Este" rows={data!.east} />
      <ConferenceTable title="Conferência Oeste" rows={data!.west} />
    </div>
  );
}

// ── Defesa das equipas ───────────────────────────────────────────────────────

function DefenseTab() {
  const { data, isLoading, isError } = useTeamDefense();
  const [stat, setStat] = useState<DefenseStat>("opp_pts");
  const rows: TeamDefenseRow[] = useMemo(
    () => [...(data?.teams ?? [])].sort((a, b) => a.ranks[stat] - b.ranks[stat]),
    [data, stat],
  );
  const empty = !!data && rows.length === 0;
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>Ordenar por mais sofridos:</span>
        <Segmented options={DEFENSE_STATS} value={stat} onChange={setStat} />
      </div>
      {isLoading || isError || empty ? <Status loading={isLoading} error={isError} empty={empty} /> : (
        <Card>
          <table className="w-full">
            <thead>
              <tr><Th>Rank</Th><Th>Equipa</Th><Th right mobile={false}>J</Th>
                <Th right mobile={stat === "opp_pts"}>PTS sofridos</Th><Th right mobile={stat === "opp_reb"}>REB sofridos</Th>
                <Th right mobile={stat === "opp_ast"}>AST sofridas</Th><Th right mobile={stat === "opp_fg3m"}>3PM sofridos</Th>
                <Th right mobile={false}>PTS marcados</Th><Th right mobile={false}>Dif.</Th></tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.team.id} className="border-t" style={{ borderColor: "var(--pw-border)" }}>
                  <Td><RankBadge rank={r.ranks[stat]} total={rows.length} /></Td>
                  <Td><TeamCell team={r.team} /></Td>
                  <Td right mobile={false}>{r.games}</Td>
                  <Td right mobile={stat === "opp_pts"}>{r.opp_pts}</Td>
                  <Td right mobile={stat === "opp_reb"}>{r.opp_reb}</Td>
                  <Td right mobile={stat === "opp_ast"}>{r.opp_ast}</Td>
                  <Td right mobile={stat === "opp_fg3m"}>{r.opp_fg3m}</Td>
                  <Td right mobile={false}>{r.pts}</Td>
                  <Td right mobile={false}>
                    <span style={{ color: r.diff >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>
                      {r.diff > 0 ? "+" : ""}{r.diff}
                    </span>
                  </Td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

// ── Defesa por posição ───────────────────────────────────────────────────────

function DvpTab() {
  const [position, setPosition] = useState<DvpPosition>("SG");
  const [stat, setStat] = useState<DvpStat>("pts");
  const { data, isLoading, isError } = useDefenseVsPosition(position);
  const rows: DvpRow[] = useMemo(
    () => [...(data?.teams ?? [])].sort((a, b) => a.ranks[stat] - b.ranks[stat]),
    [data, stat],
  );
  const empty = !!data && rows.length === 0;
  const lowCoverage = !!data && ["PG", "SG", "SF", "PF"].includes(position) && data.coverage < 0.6;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <Segmented options={POSITIONS} value={position} onChange={setPosition} />
        <Segmented options={DVP_STATS} value={stat} onChange={setStat} />
      </div>
      <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>
        Média por jogo concedida a jogadores {position}. 1º = a equipa que mais concede (favorável ao OVER).
      </p>
      {lowCoverage && (
        <p className="text-sm rounded-lg px-3 py-2" style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)" }}>
          {Math.round(data!.coverage * 100)}% dos jogos têm a posição confirmada pelos lineups da Rotowire; nos outros
          a posição é estimada pela posição da NBA e pela altura do jogador (vai ficando mais certa com os dias).
        </p>
      )}
      {isLoading || isError || empty ? <Status loading={isLoading} error={isError} empty={empty} /> : (
        <Card>
          <table className="w-full">
            <thead>
              <tr><Th>Rank</Th><Th>Equipa</Th><Th right mobile={false}>J</Th>
                {DVP_STATS.map((s) => <Th key={s.id} right mobile={s.id === stat}>{s.label}</Th>)}</tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.team.id} className="border-t" style={{ borderColor: "var(--pw-border)" }}>
                  <Td><RankBadge rank={r.ranks[stat]} total={rows.length} /></Td>
                  <Td><TeamCell team={r.team} /></Td>
                  <Td right mobile={false}>{r.games}</Td>
                  {DVP_STATS.map((s) => (
                    <Td key={s.id} right mobile={s.id === stat}>
                      <span style={s.id === stat ? { color: "var(--pw-text)", fontWeight: 700 } : undefined}>{r[s.id]}</span>
                    </Td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

// ── Página ───────────────────────────────────────────────────────────────────

export default function RankingsPage() {
  const [tab, setTab] = useState<Tab>("standings");
  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-3xl font-bold mb-2" style={{ color: "var(--pw-text)" }}>Rankings</h1>
        <p style={{ color: "var(--pw-text-secondary)" }}>
          Classificação, defesa das equipas e o que cada uma concede por posição — época atual.
        </p>
      </div>
      <div className="mb-6"><Segmented options={TABS} value={tab} onChange={setTab} /></div>
      {tab === "standings" && <StandingsTab />}
      {tab === "defense" && <DefenseTab />}
      {tab === "dvp" && <DvpTab />}
    </div>
  );
}
