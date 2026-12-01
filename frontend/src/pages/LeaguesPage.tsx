import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FiAward, FiCopy, FiCheck, FiLogOut, FiPlus, FiUsers } from "react-icons/fi";
import { ApiError } from "../api/client";
import {
  type Period, useCreateLeague, useJoinLeague, useLeaderboard, useLeague, useLeaveLeague, useMyLeagues, useSetUsername,
} from "../api/leagues";
import { useMe } from "../api/session";
import type { LeaderRow } from "../api/types";

const PERIODS: { value: Period; label: string }[] = [
  { value: "7d", label: "7 dias" },
  { value: "30d", label: "30 dias" },
  { value: "all", label: "Sempre" },
];

const card = "rounded-xl border p-5";
const cardStyle = { backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" };
const input = "w-full px-3 py-2 rounded-lg border text-sm focus:outline-none";
const inputStyle = { backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)", color: "var(--pw-text)" };

const errorText = (e: unknown) => (e instanceof ApiError ? e.message : e ? "Algo correu mal. Tenta outra vez." : null);
const money = (v: number) => `${v > 0 ? "+" : ""}€${v.toFixed(2)}`;
const medal = (rank: number) => (rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : rank);

function PeriodTabs({ value, onChange }: { value: Period; onChange: (p: Period) => void }) {
  return (
    <div className="flex rounded-lg overflow-hidden border text-sm" style={{ borderColor: "var(--pw-border)" }}>
      {PERIODS.map((p) => (
        <button
          key={p.value}
          onClick={() => onChange(p.value)}
          className="px-3 py-1.5 font-medium"
          style={value === p.value
            ? { backgroundColor: "var(--pw-accent)", color: "var(--pw-accent-text, #fff)" }
            : { color: "var(--pw-text-secondary)" }}
        >
          {p.label}
        </button>
      ))}
    </div>
  );
}

function Row({ r }: { r: LeaderRow }) {
  return (
    <tr style={{ borderTop: "1px solid var(--pw-border)", backgroundColor: r.is_me ? "var(--pw-accent-subtle)" : undefined }}>
      <td className="py-2.5 pl-3 w-10 font-bold text-center">{medal(r.rank)}</td>
      <td className="py-2.5 font-semibold">{r.username}{r.is_me && <span className="ml-2 text-xs font-normal" style={{ color: "var(--pw-accent)" }}>(tu)</span>}</td>
      <td className="py-2.5 text-center tabular-nums" style={{ color: "var(--pw-text-secondary)" }}>{r.won}/{r.bets}</td>
      <td className="py-2.5 text-right tabular-nums" style={{ color: r.roi >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>{r.roi.toFixed(1)}%</td>
      <td className="py-2.5 pr-3 text-right font-bold tabular-nums" style={{ color: r.profit >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>{money(r.profit)}</td>
    </tr>
  );
}

function Table({ rows, me }: { rows: LeaderRow[]; me?: LeaderRow | null }) {
  const showMe = me && !rows.some((r) => r.is_me);
  if (rows.length === 0) {
    return <p className="text-sm py-6 text-center" style={{ color: "var(--pw-text-muted)" }}>Ainda não há apostas decididas neste período.</p>;
  }
  return (
    <table className="w-full text-sm" style={{ color: "var(--pw-text)" }}>
      <thead>
        <tr className="text-xs uppercase" style={{ color: "var(--pw-text-muted)" }}>
          <th className="py-2 pl-3 text-center">#</th>
          <th className="py-2 text-left">Jogador</th>
          <th className="py-2 text-center" title="Apostas ganhas / decididas">Ganhas</th>
          <th className="py-2 text-right" title="Lucro a dividir pelo apostado">ROI</th>
          <th className="py-2 pr-3 text-right">Lucro</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => <Row key={r.user_id} r={r} />)}
        {showMe && (
          <>
            <tr><td colSpan={5} className="text-center text-xs py-1" style={{ color: "var(--pw-text-muted)" }}>…</td></tr>
            <Row r={me} />
          </>
        )}
      </tbody>
    </table>
  );
}

function UsernameCard({ current }: { current?: string | null }) {
  const [name, setName] = useState(current ?? "");
  const save = useSetUsername();
  return (
    <div className={card} style={cardStyle}>
      <p className="font-semibold mb-1" style={{ color: "var(--pw-text)" }}>{current ? "O teu nome público" : "Escolhe um nome público"}</p>
      <p className="text-sm mb-3" style={{ color: "var(--pw-text-secondary)" }}>
        É o nome que aparece na classificação e nas ligas. O teu email nunca é mostrado.
      </p>
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); save.mutate(name); }}>
        <input className={input} style={inputStyle} value={name} maxLength={20} placeholder="ex: guilherme_10"
               onChange={(e) => setName(e.target.value)} />
        <button className="px-4 py-2 rounded-lg text-sm font-semibold shrink-0" disabled={save.isPending || !name.trim()}
                style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}>
          {save.isSuccess ? <FiCheck /> : "Guardar"}
        </button>
      </form>
      {save.isError && <p className="text-xs mt-2" style={{ color: "var(--pw-red-text)" }}>{errorText(save.error)}</p>}
    </div>
  );
}

export default function LeaguesPage() {
  const { data: me } = useMe();
  const hasName = !!me?.username;
  const [params, setParams] = useSearchParams();
  const inviteCode = params.get("entrar");
  const [period, setPeriod] = useState<Period>("7d");
  const [selected, setSelected] = useState<number | null>(null);
  const [newName, setNewName] = useState("");
  const [code, setCode] = useState("");
  const [copied, setCopied] = useState(false);

  const board = useLeaderboard(period);
  const { data: leagues = [] } = useMyLeagues();
  const league = useLeague(selected, period);
  const create = useCreateLeague();
  const join = useJoinLeague();
  const leave = useLeaveLeague();

  const inviteLink = league.data ? `${window.location.origin}/ligas?entrar=${league.data.code}` : "";
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(inviteLink);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* sem permissão de clipboard: o link continua visível */ }
  };

  return (
    <div className="p-4 md:p-6 max-w-5xl mx-auto">
      <div className="mb-6 flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold mb-1 flex items-center gap-3" style={{ color: "var(--pw-text)" }}><FiAward /> Ligas</h1>
          <p style={{ color: "var(--pw-text-secondary)" }}>Quem ganhou mais com as apostas simuladas. Todos começam com os mesmos €1000.</p>
        </div>
        <PeriodTabs value={period} onChange={setPeriod} />
      </div>

      {inviteCode && (
        <div className={`${card} mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3`} style={{ ...cardStyle, borderColor: "var(--pw-accent)" }}>
          <p style={{ color: "var(--pw-text)" }}>Foste convidado para uma liga (código <b>{inviteCode}</b>).</p>
          {hasName ? (
            <button
              className="px-4 py-2 rounded-lg text-sm font-semibold"
              style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
              onClick={() => join.mutate(inviteCode, {
                onSuccess: (lg) => { if (lg) setSelected(lg.id); setParams({}); },
              })}
            >
              Entrar na liga
            </button>
          ) : (
            <p className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>Escolhe primeiro um nome público, aqui em baixo.</p>
          )}
        </div>
      )}

      {me && !hasName && <div className="mb-6"><UsernameCard /></div>}

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className={`${card} lg:col-span-3`} style={cardStyle}>
          {selected !== null && league.data ? (
            <>
              <div className="flex items-start justify-between gap-3 mb-3">
                <div>
                  <button onClick={() => setSelected(null)} className="text-xs mb-1" style={{ color: "var(--pw-accent)" }}>← Classificação geral</button>
                  <p className="text-lg font-bold" style={{ color: "var(--pw-text)" }}>{league.data.name}</p>
                  <p className="text-xs" style={{ color: "var(--pw-text-muted)" }}>{league.data.members} membro(s)</p>
                </div>
                <button
                  onClick={() => leave.mutate(league.data!.id, { onSuccess: () => setSelected(null) })}
                  className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-lg"
                  style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
                >
                  <FiLogOut /> Sair
                </button>
              </div>
              <div className="flex items-center gap-2 mb-4 rounded-lg px-3 py-2 text-sm" style={{ backgroundColor: "var(--pw-surface-alt)" }}>
                <span style={{ color: "var(--pw-text-secondary)" }}>Convida amigos:</span>
                <code className="font-bold" style={{ color: "var(--pw-text)" }}>{league.data.code}</code>
                <button onClick={copy} className="ml-auto inline-flex items-center gap-1 text-xs font-semibold" style={{ color: "var(--pw-accent)" }}>
                  {copied ? <><FiCheck /> Copiado</> : <><FiCopy /> Copiar link</>}
                </button>
              </div>
              <Table rows={league.data.rows} />
            </>
          ) : (
            <>
              <p className="font-semibold mb-3" style={{ color: "var(--pw-text)" }}>Classificação geral</p>
              {board.data && <Table rows={board.data.rows} me={board.data.me} />}
              {!hasName && me && (
                <p className="text-xs mt-3" style={{ color: "var(--pw-text-muted)" }}>Só aparece quem tem nome público.</p>
              )}
            </>
          )}
        </div>

        <div className="lg:col-span-2 space-y-6">
          <div className={card} style={cardStyle}>
            <p className="font-semibold mb-3 flex items-center gap-2" style={{ color: "var(--pw-text)" }}><FiUsers /> As minhas ligas</p>
            {leagues.length === 0 ? (
              <p className="text-sm mb-4" style={{ color: "var(--pw-text-muted)" }}>Ainda não estás em nenhuma liga.</p>
            ) : (
              <ul className="mb-4 space-y-1">
                {leagues.map((lg) => (
                  <li key={lg.id}>
                    <button
                      onClick={() => setSelected(lg.id)}
                      className="w-full flex justify-between items-center px-3 py-2 rounded-lg text-sm text-left"
                      style={{ backgroundColor: selected === lg.id ? "var(--pw-accent-subtle)" : "var(--pw-surface-alt)", color: "var(--pw-text)" }}
                    >
                      <span className="font-medium">{lg.name}</span>
                      <span className="text-xs" style={{ color: "var(--pw-text-muted)" }}>{lg.members} 👤</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {hasName && (
              <div className="space-y-3">
                <form className="flex gap-2" onSubmit={(e) => {
                  e.preventDefault();
                  create.mutate(newName, { onSuccess: (lg) => { setNewName(""); if (lg) setSelected(lg.id); } });
                }}>
                  <input className={input} style={inputStyle} value={newName} maxLength={40} placeholder="Nome da nova liga"
                         onChange={(e) => setNewName(e.target.value)} />
                  <button className="px-3 py-2 rounded-lg text-sm font-semibold shrink-0 inline-flex items-center gap-1"
                          disabled={!newName.trim() || create.isPending}
                          style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}>
                    <FiPlus /> Criar
                  </button>
                </form>
                <form className="flex gap-2" onSubmit={(e) => {
                  e.preventDefault();
                  join.mutate(code, { onSuccess: (lg) => { setCode(""); if (lg) setSelected(lg.id); } });
                }}>
                  <input className={`${input} uppercase`} style={inputStyle} value={code} maxLength={12} placeholder="Código de convite"
                         onChange={(e) => setCode(e.target.value)} />
                  <button className="px-3 py-2 rounded-lg text-sm font-semibold shrink-0 border" disabled={!code.trim() || join.isPending}
                          style={{ borderColor: "var(--pw-accent)", color: "var(--pw-accent)" }}>
                    Entrar
                  </button>
                </form>
                {(create.isError || join.isError) && (
                  <p className="text-xs" style={{ color: "var(--pw-red-text)" }}>{errorText(create.error ?? join.error)}</p>
                )}
              </div>
            )}
          </div>
          {hasName && <UsernameCard current={me?.username} />}
        </div>
      </div>
    </div>
  );
}
