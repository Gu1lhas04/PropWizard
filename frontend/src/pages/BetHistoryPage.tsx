import { useState, useMemo } from "react";
import { useBetHistory } from "../api/bets";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import {
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
} from "recharts";
import { motion } from "framer-motion";
import { FiTrendingUp, FiTrendingDown, FiClock, FiTarget, FiDollarSign, FiPercent } from "react-icons/fi";
import { ShareBetButton } from "../components/ShareBetButton";
import type { ShareBet } from "../lib/shareBetImage";

interface BetItem {
    player_name: string;
    player_image?: string;
    team_abbr?: string;
    opponent?: string;
    matchup?: string;
    stat: string;
    line: number;
    selection: string;
    odds: number;
    game_date?: string;
    game_time?: string | null;
    is_home?: boolean | null;
    result?: string | null;
}

interface Bet {
    id: number;
    wager: number;
    odds: number;
    payout: number;
    status: string;
    created_at: string;
    items: BetItem[];
}

type StatusFilter = "ALL" | "PENDING" | "WON" | "LOST";

/** A aposta do histórico no formato da imagem para partilhar (só odds, sem valores). */
function toShareBet(bet: Bet): ShareBet {
    return {
        total_odds: bet.odds,
        status: (["WON", "LOST", "CANCELLED"].includes(bet.status) ? bet.status : "PENDING") as ShareBet["status"],
        selections: bet.items.map((item) => ({
            player_name: item.player_name,
            player_image: item.player_image,
            stat: item.stat,
            line: item.line,
            selection: item.selection === "UNDER" ? "UNDER" : "OVER",
            odds: item.odds,
            result: item.result,
            opponent: item.opponent,
            is_home: item.is_home,
            game_time: item.game_time ?? item.game_date?.slice(0, 10),
        })),
    };
}

export default function BetHistoryPage() {
    const { data, isLoading: loading } = useBetHistory();
    const bets = useMemo(() => (data ?? []) as Bet[], [data]);
    const [statusFilter, setStatusFilter] = useState<StatusFilter>("ALL");

    const chartData = useMemo(() => {
        const sortedBets = [...bets].sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime());

        const changes = sortedBets.map(bet =>
            bet.status === "WON" ? bet.payout - bet.wager : bet.status === "LOST" ? -bet.wager : 0
        );
        const data = sortedBets.map((bet, i) => {
            const balance = changes.slice(0, i + 1).reduce((sum, c) => sum + c, 0);
            return {
                key: bet.created_at,
                label: format(new Date(bet.created_at), "dd/MM HH:mm"),
                balance: balance,
            };
        });

        if (data.length > 0) {
            return [{ key: 'start', label: 'Start', balance: 0 }, ...data];
        }
        return [];
    }, [bets]);

    const totalProfit = chartData.length > 0 ? chartData[chartData.length - 1].balance : 0;

    const totalWon = useMemo(() => bets.filter(b => b.status === "WON").length, [bets]);
    const totalLost = useMemo(() => bets.filter(b => b.status === "LOST").length, [bets]);
    const totalPending = useMemo(() => bets.filter(b => b.status === "PENDING").length, [bets]);
    const winRate = useMemo(() => (totalWon + totalLost) > 0 ? (totalWon / (totalWon + totalLost)) * 100 : 0, [totalWon, totalLost]);
    const totalWagered = useMemo(() => bets.reduce((acc, b) => acc + b.wager, 0), [bets]);

    const filteredBets = useMemo(() => statusFilter === "ALL" ? bets : bets.filter(b => b.status === statusFilter), [bets, statusFilter]);

    const filterButtons: { key: StatusFilter; label: string; color: string; count: number }[] = [
        { key: "ALL", label: "Todas", color: "blue", count: bets.length },
        { key: "PENDING", label: "Pendentes", color: "yellow", count: totalPending },
        { key: "WON", label: "Ganhas", color: "green", count: totalWon },
        { key: "LOST", label: "Perdidas", color: "red", count: totalLost },
    ];

    if (loading) return (
        <div className="p-8 text-center animate-pulse" style={{ color: "var(--pw-text-muted)" }}>
            A carregar historico...
        </div>
    );

    return (
        <div className="p-6 max-w-[1600px] mx-auto space-y-6 h-[calc(100vh-80px)] overflow-y-auto">

            {/* Header */}
            <div className="flex justify-between items-center shrink-0">
                <h1 className="text-2xl font-bold" style={{ color: "var(--pw-text)" }}>Historico & Performance</h1>
            </div>

            {/* Stats Cards + Graph Row */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

                {/* Stats Cards Column */}
                <div className="lg:col-span-3 grid grid-cols-2 lg:grid-cols-1 gap-4">
                    <motion.div
                        className="rounded-2xl border p-5 flex items-center gap-4"
                        style={{
                            backgroundColor: totalProfit >= 0 ? "var(--pw-green-soft)" : "var(--pw-red-soft)",
                            borderColor: totalProfit >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)",
                            borderWidth: "1px",
                        }}
                        whileHover={{ scale: 1.02 }}
                        transition={{ type: "tween", duration: 0.12 }}
                    >
                        <div
                            className="w-11 h-11 rounded-xl flex items-center justify-center"
                            style={{ backgroundColor: totalProfit >= 0 ? "var(--pw-green-soft)" : "var(--pw-red-soft)" }}
                        >
                            {totalProfit >= 0
                                ? <FiTrendingUp className="w-5 h-5" style={{ color: "var(--pw-green-text)" }} />
                                : <FiTrendingDown className="w-5 h-5" style={{ color: "var(--pw-red-text)" }} />
                            }
                        </div>
                        <div>
                            <div className="text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pw-text-muted)" }}>Lucro Total</div>
                            <div className="text-2xl font-bold leading-tight" style={{ color: totalProfit >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>
                                {totalProfit >= 0 ? "+" : ""}€{totalProfit.toFixed(2)}
                            </div>
                        </div>
                    </motion.div>

                    <motion.div
                        className="rounded-2xl border p-5 flex items-center gap-4"
                        style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                        whileHover={{ scale: 1.02 }}
                        transition={{ type: "tween", duration: 0.12 }}
                    >
                        <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ backgroundColor: "var(--pw-blue-soft)" }}>
                            <FiTarget className="w-5 h-5" style={{ color: "var(--pw-blue-text)" }} />
                        </div>
                        <div>
                            <div className="text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pw-text-muted)" }}>Win Rate</div>
                            <div className="text-2xl font-bold leading-tight" style={{ color: "var(--pw-text)" }}>{winRate.toFixed(0)}%</div>
                            <div className="text-[10px]" style={{ color: "var(--pw-text-muted)" }}>{totalWon}W - {totalLost}L</div>
                        </div>
                    </motion.div>

                    <motion.div
                        className="rounded-2xl border p-5 flex items-center gap-4"
                        style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                        whileHover={{ scale: 1.02 }}
                        transition={{ type: "tween", duration: 0.12 }}
                    >
                        <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ backgroundColor: "var(--pw-purple-soft)" }}>
                            <FiDollarSign className="w-5 h-5" style={{ color: "var(--pw-purple-text)" }} />
                        </div>
                        <div>
                            <div className="text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pw-text-muted)" }}>Total Apostado</div>
                            <div className="text-2xl font-bold leading-tight" style={{ color: "var(--pw-text)" }}>€{totalWagered.toFixed(2)}</div>
                        </div>
                    </motion.div>

                    <motion.div
                        className="rounded-2xl border p-5 flex items-center gap-4"
                        style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                        whileHover={{ scale: 1.02 }}
                        transition={{ type: "tween", duration: 0.12 }}
                    >
                        <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ backgroundColor: "var(--pw-amber-soft)" }}>
                            <FiPercent className="w-5 h-5" style={{ color: "var(--pw-amber-text)" }} />
                        </div>
                        <div>
                            <div className="text-[10px] font-bold uppercase tracking-wider" style={{ color: "var(--pw-text-muted)" }}>ROI</div>
                            <div className="text-2xl font-bold leading-tight" style={{ color: totalProfit >= 0 ? "var(--pw-green-text)" : "var(--pw-red-text)" }}>
                                {totalWagered > 0 ? `${((totalProfit / totalWagered) * 100).toFixed(1)}%` : "0%"}
                            </div>
                        </div>
                    </motion.div>
                </div>

                {/* Chart Column */}
                <div
                    className="lg:col-span-9 rounded-2xl border p-6 flex flex-col min-h-[380px]"
                    style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                >
                    <h3 className="text-sm font-semibold mb-4" style={{ color: "var(--pw-text-secondary)" }}>Evolucao da Banca</h3>
                    <div className="flex-1 min-h-0">
                        {chartData.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={chartData}>
                                    <defs>
                                        <linearGradient id="colorBalance" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor={totalProfit >= 0 ? "#10B981" : "#EF4444"} stopOpacity={0.15} />
                                            <stop offset="95%" stopColor={totalProfit >= 0 ? "#10B981" : "#EF4444"} stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--pw-chart-grid)" />
                                    <XAxis dataKey="key" tickFormatter={(v) => v === 'start' ? 'Start' : format(new Date(v), "dd/MM")} axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: 'var(--pw-text-muted)' }} />
                                    <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: 'var(--pw-text-muted)' }} tickFormatter={(v) => `€${v}`} />
                                    <Tooltip
                                        contentStyle={{
                                            borderRadius: '12px',
                                            border: '1px solid var(--pw-tooltip-border)',
                                            boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                                            backgroundColor: 'var(--pw-tooltip-bg)',
                                            color: 'var(--pw-text)',
                                        }}
                                        labelFormatter={(key) => key === 'start' ? 'Start' : format(new Date(key), "dd MMM HH:mm", { locale: ptBR })}
                                        formatter={(val: number) => [`€${val.toFixed(2)}`, 'Lucro Acumulado']}
                                    />
                                    <Area
                                        type="monotone"
                                        dataKey="balance"
                                        stroke={totalProfit >= 0 ? "#10B981" : "#EF4444"}
                                        strokeWidth={2.5}
                                        fill="url(#colorBalance)"
                                    />
                                </AreaChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="flex items-center justify-center h-full text-sm" style={{ color: "var(--pw-text-muted)" }}>
                                Sem dados para o grafico
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Filter Tabs + Bet List */}
            <div>
                {/* Status Filter Tabs */}
                <div className="flex items-center gap-2 mb-4 overflow-x-auto pb-1 -mx-1 px-1">
                    {filterButtons.map(({ key, label, color, count }) => {
                        const active = statusFilter === key;
                        const colorMap: Record<string, { activeBg: string; activeText: string }> = {
                            blue:   { activeBg: "#3b82f6", activeText: "#ffffff" },
                            yellow: { activeBg: "#eab308", activeText: "#ffffff" },
                            green:  { activeBg: "#16a34a", activeText: "#ffffff" },
                            red:    { activeBg: "#dc2626", activeText: "#ffffff" },
                        };
                        const c = colorMap[color];
                        return (
                            <motion.button
                                key={key}
                                onClick={() => setStatusFilter(key)}
                                className="px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 cursor-pointer relative shrink-0 whitespace-nowrap"
                                style={active
                                    ? { backgroundColor: c.activeBg, color: c.activeText }
                                    : { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)", border: "1px solid var(--pw-border)" }
                                }
                                whileHover={{ scale: 1.05 }}
                                whileTap={{ scale: 0.95 }}
                                transition={{ type: "tween", duration: 0.12 }}
                            >
                                {label}
                                <span
                                    className="text-xs px-1.5 py-0.5 rounded-full font-bold"
                                    style={active
                                        ? { backgroundColor: "rgba(255,255,255,0.2)", color: "rgba(255,255,255,0.9)" }
                                        : { backgroundColor: "var(--pw-progress-bg)", color: "var(--pw-text-muted)" }
                                    }
                                >
                                    {count}
                                </span>
                            </motion.button>
                        );
                    })}
                </div>

                {/* Bet Cards */}
                <div className="space-y-4 pb-10">
                    {filteredBets.length === 0 ? (
                        <div
                            className="text-center py-12 rounded-2xl border border-dashed"
                            style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                        >
                            <p style={{ color: "var(--pw-text-muted)" }}>
                                {statusFilter === "ALL"
                                    ? "Ainda nao ha registo de apostas."
                                    : `Nenhuma aposta com status "${filterButtons.find(f => f.key === statusFilter)?.label}".`}
                            </p>
                        </div>
                    ) : (
                        filteredBets.map((bet, betIdx) => (
                            <motion.div
                                key={bet.id}
                                className="rounded-xl border overflow-hidden"
                                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                                initial={{ opacity: 0, y: 12 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ type: "tween", duration: 0.2, delay: betIdx * 0.03 }}
                                whileHover={{ boxShadow: "var(--pw-glow-accent)" }}
                            >
                                {/* Bet Header */}
                                <div
                                    className="px-4 py-3 flex flex-wrap gap-y-2 justify-between items-center"
                                    style={{ backgroundColor: "var(--pw-surface-alt)", borderBottom: "1px solid var(--pw-border)" }}
                                >
                                    <div className="flex items-center gap-3">
                                        <span
                                            className="px-2.5 py-1 rounded-md text-[10px] font-bold ring-1 ring-inset uppercase"
                                            style={
                                                bet.status === "WON"
                                                    ? { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)", boxShadow: "inset 0 0 0 1px var(--pw-green-text)" }
                                                    : bet.status === "LOST"
                                                    ? { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)", boxShadow: "inset 0 0 0 1px var(--pw-red-text)" }
                                                    : bet.status === "CANCELLED"
                                                    ? { backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)", boxShadow: "inset 0 0 0 1px var(--pw-text-muted)" }
                                                    : { backgroundColor: "var(--pw-yellow-soft)", color: "var(--pw-yellow-text)", boxShadow: "inset 0 0 0 1px var(--pw-yellow-text)" }
                                            }
                                        >
                                            {bet.status === "WON" ? "Ganha" : bet.status === "LOST" ? "Perdida" : bet.status === "CANCELLED" ? "Cancelada" : "Pendente"}
                                        </span>
                                        <span className="text-xs flex items-center gap-1 whitespace-nowrap" style={{ color: "var(--pw-text-muted)" }}>
                                            <FiClock className="w-3 h-3" />
                                            {format(new Date(bet.created_at), "dd MMM HH:mm", { locale: ptBR })}
                                        </span>
                                        {bet.items.length > 1 && (
                                            <span
                                                className="text-[10px] font-bold px-2 py-0.5 rounded-md border"
                                                style={{ color: "var(--pw-purple-text)", backgroundColor: "var(--pw-purple-soft)", borderColor: "var(--pw-purple-text)" }}
                                            >
                                                Combinada x{bet.items.length}
                                            </span>
                                        )}
                                    </div>
                                    <div className="flex items-center gap-3">
                                        {bet.status !== "CANCELLED" && <ShareBetButton bet={toShareBet(bet)} />}
                                    <div className="text-right">
                                        <div className="text-sm font-semibold flex items-center gap-1">
                                            <span style={{ color: "var(--pw-text)" }}>€{bet.wager.toFixed(2)}</span>
                                            <span className="mx-0.5" style={{ color: "var(--pw-text-muted)" }}>&rarr;</span>
                                            <span style={{
                                                color: bet.status === "WON" ? "var(--pw-green-text)" : bet.status === "LOST" ? "var(--pw-red-text)" : "var(--pw-text-muted)",
                                                textDecoration: bet.status === "LOST" ? "line-through" : "none",
                                            }}>
                                                €{bet.payout.toFixed(2)}
                                            </span>
                                        </div>
                                    </div>
                                    </div>
                                </div>

                                {/* Bet Items */}
                                <div style={{ borderColor: "var(--pw-border)" }}>
                                    {bet.items.map((item, idx) => (
                                        <div
                                            key={idx}
                                            className="p-3 flex items-center gap-3 transition-colors"
                                            style={{ borderTop: idx > 0 ? "1px solid var(--pw-border)" : undefined }}
                                        >
                                            <div className="relative shrink-0">
                                                <img
                                                    src={item.player_image || `https://cdn.nba.com/headshots/nba/latest/1040x760/fallback.png`}
                                                    alt={item.player_name}
                                                    onError={(e) => { e.currentTarget.src = "https://cdn.nba.com/headshots/nba/latest/1040x760/fallback.png"; }}
                                                    className="w-11 h-11 rounded-full object-cover border"
                                                    style={{ borderColor: "var(--pw-border)", backgroundColor: "var(--pw-surface-alt)" }}
                                                />
                                            </div>

                                            <div className="flex-1 min-w-0">
                                                <div className="flex items-center gap-2">
                                                    <span className="font-bold text-sm truncate" style={{ color: "var(--pw-text)" }}>{item.player_name}</span>
                                                    {item.team_abbr && item.team_abbr !== "N/A" && (
                                                        <span
                                                            className="text-[10px] px-1.5 py-0.5 rounded border"
                                                            style={{ color: "var(--pw-text-muted)", backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)" }}
                                                        >
                                                            {item.team_abbr}
                                                        </span>
                                                    )}
                                                </div>
                                                <div className="text-xs flex items-center gap-1 mt-0.5" style={{ color: "var(--pw-text-muted)" }}>
                                                    {item.opponent && item.opponent !== "N/A" ? (
                                                        <span>vs <span className="font-semibold">{item.opponent}</span></span>
                                                    ) : (
                                                        <span>{item.matchup || "Jogo NBA"}</span>
                                                    )}
                                                    {item.game_date && (
                                                        <span className="ml-1" style={{ color: "var(--pw-text-muted)" }}>
                                                            &middot; {format(new Date(item.game_date), "dd MMM", { locale: ptBR })}
                                                        </span>
                                                    )}
                                                </div>
                                            </div>

                                            <div className="text-right shrink-0">
                                                <div className="text-[10px] uppercase font-bold mb-0.5" style={{ color: "var(--pw-text-muted)" }}>{item.stat}</div>
                                                <div className="flex items-center justify-end gap-2">
                                                    {item.result === "VOID" ? (
                                                        <span
                                                            className="text-xs font-bold px-2 py-0.5 rounded border"
                                                            style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-muted)", borderColor: "var(--pw-text-muted)" }}
                                                        >
                                                            DNP — Void
                                                        </span>
                                                    ) : (
                                                        <span
                                                            className="text-xs font-bold px-2 py-0.5 rounded border"
                                                            style={
                                                                item.selection === "OVER"
                                                                    ? { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)", borderColor: "var(--pw-green-text)" }
                                                                    : { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)", borderColor: "var(--pw-red-text)" }
                                                            }
                                                        >
                                                            {item.selection === "OVER" ? "Over" : "Under"} {item.line}
                                                        </span>
                                                    )}
                                                    <span className="text-xs font-mono" style={{ color: "var(--pw-text-muted)" }}>@{item.odds.toFixed(2)}</span>
                                                </div>
                                            </div>
                                        </div>
                                    ))}
                                </div>

                                {/* Footer */}
                                <div
                                    className="px-4 py-2 flex justify-end items-center gap-2"
                                    style={{ backgroundColor: "var(--pw-surface-alt)", borderTop: "1px solid var(--pw-border)" }}
                                >
                                    <span className="text-[10px] uppercase tracking-wider font-bold" style={{ color: "var(--pw-text-muted)" }}>Odd Total</span>
                                    <span
                                        className="text-sm font-bold px-2 py-0.5 rounded border"
                                        style={{ color: "var(--pw-text)", backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                                    >
                                        {bet.odds.toFixed(2)}
                                    </span>
                                </div>
                            </motion.div>
                        ))
                    )}
                </div>
            </div>
        </div>
    );
}
