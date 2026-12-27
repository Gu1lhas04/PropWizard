import { usePropsAnalysis, useTeams } from "../api/queries";
import type { BlowoutInfo, BookOffer, DvpInfo, LineMovement, Projection } from "../api/types";
import { EvBadge, ProjectionCell } from "../components/ProjectionBadge";
import { bestEv } from "../lib/projection";
import { BlowoutBadge } from "../components/BlowoutBadge";
import { LineMoveBadge, OddsMoveArrow } from "../components/LineMovement";
import { OddsCompareButton } from "../components/OddsCompare";
import { BookLogo } from "../components/BookLogo";
import { DvpBadge } from "../components/DvpBadge";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { useUser } from "@/context/UserContext";
import { FiChevronDown, FiChevronUp, FiPlus, FiCheck, FiLock, FiSliders } from "react-icons/fi";
import { useBetSlip, type BetSlipItem } from "@/context/BetSlipContext";

interface PropAnalysis {
    player_id: number;
    player_name: string;
    player_image: string | null;
    team_id: number | null;
    team_name: string;
    team_image: string | null;
    market_key: string;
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
    over_book?: string | null;
    under_book?: string | null;
    offers?: BookOffer[];
    movement?: LineMovement | null;
    blowout?: BlowoutInfo | null;
    projection?: Projection | null;
    is_sample?: boolean;
    opponent_team: string | null;
    opponent_team_id: number | null;
    opponent_image: string | null;
    game_date: string | null;
    game_datetime?: string | null;
    game_id: string | null;
    is_home: boolean | null;
    opponent_dvp?: DvpInfo | null;
}



export default function PropsAnalysisPage() {
    const [lookback, setLookback] = useState(10);
    const { user, isPremium, loading: userLoading } = useUser();
    const [selectedTeamId, setSelectedTeamId] = useState<string>("");
    const [selectedStat, setSelectedStat] = useState<string>("all");
    const [collapsedTeams, setCollapsedTeams] = useState<Set<string>>(new Set());
    const [minOdds, setMinOdds] = useState<number>(0);
    // no telemóvel os filtros começam recolhidos (ocupavam um ecrã inteiro)
    const [filtersOpen, setFiltersOpen] = useState(false);
    const navigate = useNavigate();

    const { data: teams = [] } = useTeams();
    const { data: propsData, isLoading: loading } = usePropsAnalysis(
        { lookback, teamId: selectedTeamId ? Number(selectedTeamId) : null },
        // sem Premium, a API devolve só a amostra grátis do dia
        { enabled: !!user },
    );
    const propsList = (propsData ?? []) as PropAnalysis[];

    const formatOdds = (odds: number | null): string => {
        if (!odds) return "-";
        return odds.toFixed(2);
    };

    const getHitRateColor = (rate: number): string => {
        if (rate >= 0.7) return "bg-green-500";
        if (rate >= 0.5) return "bg-yellow-500";
        return "bg-red-500";
    };

    const getHitRateTextColor = (rate: number): string => {
        if (rate >= 0.7) return "var(--pw-green-text)";
        if (rate >= 0.5) return "var(--pw-yellow-text)";
        return "var(--pw-red-text)";
    };

    const toggleTeam = (teamName: string) => {
        setCollapsedTeams((prev) => {
            const next = new Set(prev);
            if (next.has(teamName)) {
                next.delete(teamName);
            } else {
                next.add(teamName);
            }
            return next;
        });
    };

    const filtered = propsList.filter((p) => {
        if (selectedStat !== "all" && p.stat_label !== selectedStat) return false;
        // a amostra grátis é ao acaso: mostra-se mesmo abaixo dos 80%
        if (isPremium && Math.max(p.hit_rate, p.under_hit_rate) < 0.8) return false;
        if (minOdds > 0) {
            const bestOdds = Math.max(p.over_odds ?? 0, p.under_odds ?? 0);
            if (bestOdds < minOdds) return false;
        }
        return true;
    });

    const sorted = [...filtered].sort((a, b) => b.hit_rate - a.hit_rate);

    const grouped: Record<string, { team_image: string | null; props: PropAnalysis[] }> = {};
    for (const p of sorted) {
        const key = p.team_name;
        if (!grouped[key]) {
            grouped[key] = { team_image: p.team_image, props: [] };
        }
        grouped[key].props.push(p);
    }

    const teamEntries = Object.entries(grouped).sort(
        (a, b) => b[1].props.length - a[1].props.length
    );

    const { addItem, removeItem, isInSlip } = useBetSlip();

    const makeBetItem = (prop: PropAnalysis, selection: "over" | "under"): BetSlipItem => {
        const odds = selection === "over" ? prop.over_odds : prop.under_odds;
        return {
            id: `${prop.player_id}_${prop.market_key}_${selection}`,
            player_id: prop.player_id,
            player_name: prop.player_name,
            player_image: prop.player_image,
            stat_label: prop.stat_label,
            market_key: prop.market_key,
            line: prop.line,
            selection,
            odds: odds ?? 1.91,
            opponent_team: prop.opponent_team,
            opponent_team_id: prop.opponent_team_id ?? null,
            opponent_image: prop.opponent_image,
            game_date: prop.game_date,
            game_datetime: prop.game_datetime ?? null,
            game_id: prop.game_id ?? null,
            is_home: prop.is_home,
        };
    };

    const handleToggleBet = (prop: PropAnalysis, selection: "over" | "under") => {
        const id = `${prop.player_id}_${prop.market_key}_${selection}`;
        if (isInSlip(id)) {
            removeItem(id);
        } else {
            addItem(makeBetItem(prop, selection));
        }
    };

    const statTypes = Array.from(new Set(propsList.map((p) => p.stat_label))).sort();

    /** Cartão de uma prop no telemóvel (a tabela de 10 colunas não cabe). */
    const renderMobileCard = (prop: PropAnalysis) => {
        const ev = bestEv(prop.projection);
        const sideButton = (selection: "over" | "under") => {
            const odds = selection === "over" ? prop.over_odds : prop.under_odds;
            const book = selection === "over" ? prop.over_book : prop.under_book;
            const rate = selection === "over" ? prop.hit_rate : prop.under_hit_rate;
            const inSlip = isInSlip(`${prop.player_id}_${prop.market_key}_${selection}`);
            const color = selection === "over" ? "var(--pw-green-text)" : "var(--pw-red-text)";
            return (
                <button
                    onClick={(e) => { e.stopPropagation(); if (odds) handleToggleBet(prop, selection); }}
                    disabled={!odds}
                    className="flex-1 rounded-xl px-3 py-2.5 text-left border transition-colors disabled:opacity-40"
                    style={inSlip
                        ? { backgroundColor: selection === "over" ? "#16a34a" : "#dc2626", borderColor: "transparent", color: "#fff" }
                        : { backgroundColor: selection === "over" ? "var(--pw-green-soft)" : "var(--pw-red-soft)", borderColor: color, color }}
                >
                    <div className="flex items-center justify-between text-xs font-semibold">
                        <span className="inline-flex items-center gap-1">
                            {inSlip ? <FiCheck /> : <FiPlus />} {selection === "over" ? "Over" : "Under"} {prop.line}
                        </span>
                        <span>{prop.total_games > 0 ? `${Math.round(rate * 100)}%` : ""}</span>
                    </div>
                    <div className="flex items-center justify-between mt-0.5">
                        <span className="text-lg font-black tabular-nums">{formatOdds(odds)}</span>
                        {book && !inSlip && <BookLogo name={book} size={14} />}
                    </div>
                </button>
            );
        };
        return (
            <div
                key={`${prop.player_id}-${prop.market_key}`}
                className="px-4 py-3"
                style={{ borderTop: "1px solid var(--pw-border)" }}
                onClick={() => navigate(`/player/${prop.player_id}?stat=${encodeURIComponent(prop.stat_label)}`)}
            >
                <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                        <p className="font-semibold truncate" style={{ color: "var(--pw-accent)" }}>{prop.player_name}</p>
                        <p className="text-xs" style={{ color: "var(--pw-text-muted)" }}>
                            {prop.opponent_team ? `${prop.is_home === false ? "@" : "vs"} ${prop.opponent_team}` : ""}
                        </p>
                    </div>
                    <div className="text-right shrink-0">
                        <span className="text-xs font-bold px-2 py-0.5 rounded-md mr-1.5"
                              style={{ backgroundColor: "var(--pw-blue-soft, var(--pw-surface-alt))", color: "var(--pw-blue-text, var(--pw-accent))" }}>
                            {prop.stat_label}
                        </span>
                        <span className="text-lg font-bold" style={{ color: "var(--pw-text)" }}>{prop.line}</span>
                    </div>
                </div>
                <div className="flex items-center gap-3 text-xs mt-1.5" style={{ color: "var(--pw-text-secondary)" }}>
                    <span>Média <b style={{ color: "var(--pw-text)" }}>{prop.total_games > 0 ? prop.player_avg : "-"}</b></span>
                    {prop.projection && <span>Proj. <b style={{ color: "var(--pw-text)" }}>{prop.projection.value}</b></span>}
                    <span>{prop.hits}/{prop.total_games} over</span>
                    <span className="ml-auto" onClick={(e) => e.stopPropagation()}>
                        <OddsCompareButton offers={prop.offers} line={prop.line} />
                    </span>
                </div>
                <div className="flex flex-wrap gap-1.5 mt-2 empty:hidden">
                    <DvpBadge info={prop.opponent_dvp} stat={prop.stat_label} />
                    <BlowoutBadge info={prop.blowout} />
                    {ev && <EvBadge side={ev.side} ev={ev.ev} />}
                    <LineMoveBadge movement={prop.movement} />
                </div>
                <div className="flex gap-2 mt-2.5">
                    {sideButton("over")}
                    {sideButton("under")}
                </div>
            </div>
        );
    };

    if (userLoading) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: "var(--pw-bg)" }}>
                <div className="animate-spin rounded-full h-8 w-8 border-b-2" style={{ borderColor: "var(--pw-accent)" }} />
            </div>
        );
    }

    if (!user) {
        return (
            <div className="min-h-screen flex flex-col items-center justify-center gap-5 p-6"
                style={{ backgroundColor: "var(--pw-bg)" }}>
                <div className="rounded-full p-4" style={{ backgroundColor: "var(--pw-accent-subtle)" }}>
                    <FiLock size={32} style={{ color: "var(--pw-accent)" }} />
                </div>
                <h2 className="text-2xl font-bold text-center" style={{ color: "var(--pw-text)" }}>
                    Props Analysis é Premium
                </h2>
                <p className="text-sm text-center max-w-sm" style={{ color: "var(--pw-text-muted)" }}>
                    Entra na tua conta para veres 3 props grátis por dia, ou vê os planos para teres acesso a todas.
                </p>
                <div className="flex gap-3">
                    <button
                        onClick={() => navigate("/login")}
                        className="px-6 py-2.5 rounded-lg font-semibold hover:opacity-80 transition-opacity border"
                        style={{ borderColor: "var(--pw-accent)", color: "var(--pw-accent)" }}
                    >
                        Entrar
                    </button>
                    <button
                        onClick={() => navigate("/premium")}
                        className="px-6 py-2.5 rounded-lg font-semibold hover:opacity-80 transition-opacity"
                        style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
                    >
                        Ver planos
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="p-4 md:p-6 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-4 md:mb-8">
                <h1 className="text-3xl font-bold mb-2" style={{ color: "var(--pw-text)" }}>
                    Analise de Props
                </h1>
                <p style={{ color: "var(--pw-text-secondary)" }}>
                    Todas as props com taxa de acerto ·{" "}
                    <button onClick={() => navigate("/props-analysis/historial")} className="font-semibold hover:underline" style={{ color: "var(--pw-accent)" }}>
                        Ver o historial das recomendações →
                    </button>
                </p>
            </div>

            {!isPremium && (
                <div
                    className="rounded-xl border p-4 mb-6 flex flex-col sm:flex-row sm:items-center gap-3 justify-between"
                    style={{ backgroundColor: "var(--pw-accent-subtle)", borderColor: "var(--pw-accent)" }}
                >
                    <div className="flex items-start gap-3">
                        <FiLock className="mt-0.5 shrink-0" style={{ color: "var(--pw-accent)" }} />
                        <div>
                            <p className="font-semibold text-sm" style={{ color: "var(--pw-text)" }}>
                                Amostra grátis: 3 props escolhidas ao acaso, novas todos os dias
                            </p>
                            <p className="text-xs" style={{ color: "var(--pw-text-secondary)" }}>
                                Com Premium vês todas as props, as de maior taxa de acerto e a comparação das casas de apostas.
                            </p>
                        </div>
                    </div>
                    <button
                        onClick={() => navigate("/premium")}
                        className="px-4 py-2 rounded-lg text-sm font-semibold hover:opacity-80 transition-opacity shrink-0"
                        style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
                    >
                        Ver planos
                    </button>
                </div>
            )}

            {/* Filters */}
            <div
                className="rounded-xl border p-4 md:p-6 mb-4 md:mb-6"
                style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
            >
                <button
                    onClick={() => setFiltersOpen((v) => !v)}
                    className="md:hidden w-full flex items-center justify-between text-sm font-semibold"
                    style={{ color: "var(--pw-text)" }}
                >
                    <span className="inline-flex items-center gap-2">
                        <FiSliders />
                        Filtros
                        <span className="font-normal" style={{ color: "var(--pw-text-muted)" }}>
                            · {lookback === 0 ? "Season" : `L${lookback}`}
                            {selectedStat !== "all" && ` · ${selectedStat}`}
                            {selectedTeamId && ` · ${teams.find((t) => String(t.id) === selectedTeamId)?.name ?? ""}`}
                            {minOdds > 0 && ` · ${minOdds}+`}
                        </span>
                    </span>
                    {filtersOpen ? <FiChevronUp /> : <FiChevronDown />}
                </button>
                <div className={`${filtersOpen ? "grid mt-4" : "hidden"} md:grid md:mt-0 grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4`}>
                    {/* Period Selector */}
                    <div>
                        <label className="block text-sm font-medium mb-2" style={{ color: "var(--pw-text-secondary)" }}>
                            Periodo
                        </label>
                        <div className="flex rounded-lg overflow-hidden border" style={{ borderColor: "var(--pw-border)" }}>
                            {[
                                { value: 10, label: "L10" },
                                { value: 20, label: "L20" },
                                { value: 0, label: "Season" },
                            ].map((opt) => (
                                <motion.button
                                    key={opt.value}
                                    onClick={() => setLookback(opt.value)}
                                    className="flex-1 py-2 text-sm font-medium cursor-pointer"
                                    style={
                                        lookback === opt.value
                                            ? { backgroundColor: "var(--pw-accent)", color: "var(--pw-accent-text)" }
                                            : { backgroundColor: "var(--pw-surface)", color: "var(--pw-text-secondary)" }
                                    }
                                    whileTap={{ scale: 0.93 }}
                                    transition={{ type: "tween", duration: 0.1 }}
                                >
                                    {opt.label}
                                </motion.button>
                            ))}
                        </div>
                    </div>

                    {/* Team Filter */}
                    <div>
                        <label className="block text-sm font-medium mb-2" style={{ color: "var(--pw-text-secondary)" }}>
                            Equipa
                        </label>
                        <select
                            value={selectedTeamId}
                            onChange={(e) => setSelectedTeamId(e.target.value)}
                            className="w-full px-4 py-2 rounded-lg focus:outline-none"
                            style={{
                                backgroundColor: "var(--pw-input-bg)",
                                borderColor: "var(--pw-input-border)",
                                border: "1px solid var(--pw-input-border)",
                                color: "var(--pw-text)",
                            }}
                        >
                            <option value="">Todas</option>
                            {teams.map((t) => (
                                <option key={t.id} value={t.id}>
                                    {t.name}
                                </option>
                            ))}
                        </select>
                    </div>

                    {/* Stat Filter */}
                    <div>
                        <label className="block text-sm font-medium mb-2" style={{ color: "var(--pw-text-secondary)" }}>
                            Estatistica
                        </label>
                        <select
                            value={selectedStat}
                            onChange={(e) => setSelectedStat(e.target.value)}
                            className="w-full px-4 py-2 rounded-lg focus:outline-none"
                            style={{
                                backgroundColor: "var(--pw-input-bg)",
                                border: "1px solid var(--pw-input-border)",
                                color: "var(--pw-text)",
                            }}
                        >
                            <option value="all">Todas</option>
                            {statTypes.map((stat) => (
                                <option key={stat} value={stat}>
                                    {stat}
                                </option>
                            ))}
                        </select>
                    </div>

                    {/* Min Odds Filter */}
                    <div>
                        <label className="block text-sm font-medium mb-2" style={{ color: "var(--pw-text-secondary)" }}>
                            Odd Minima
                        </label>
                        <div className="flex rounded-lg overflow-hidden border" style={{ borderColor: "var(--pw-border)" }}>
                            {[
                                { value: 0, label: "Todas" },
                                { value: 1.5, label: "1.5+" },
                                { value: 1.8, label: "1.8+" },
                                { value: 2.0, label: "2.0+" },
                                { value: 2.5, label: "2.5+" },
                            ].map((opt) => (
                                <motion.button
                                    key={opt.value}
                                    onClick={() => setMinOdds(opt.value)}
                                    className="flex-1 py-2 text-sm font-medium cursor-pointer"
                                    style={
                                        minOdds === opt.value
                                            ? { backgroundColor: "var(--pw-accent)", color: "var(--pw-accent-text)" }
                                            : { backgroundColor: "var(--pw-surface)", color: "var(--pw-text-secondary)" }
                                    }
                                    whileTap={{ scale: 0.93 }}
                                    transition={{ type: "tween", duration: 0.1 }}
                                >
                                    {opt.label}
                                </motion.button>
                            ))}
                        </div>
                    </div>
                </div>
            </div>

            {/* Loading */}
            {loading && (
                <div className="text-center py-12">
                    <p style={{ color: "var(--pw-text-muted)" }}>A carregar props...</p>
                </div>
            )}

            {/* Results Count */}
            {!loading && (
                <div className="mb-4">
                    <p className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>
                        {filtered.length} prop{filtered.length !== 1 ? "s" : ""} encontrada{filtered.length !== 1 ? "s" : ""}
                        {" "}em {teamEntries.length} equipa{teamEntries.length !== 1 ? "s" : ""}
                    </p>
                </div>
            )}

            {/* Empty State */}
            {!loading && filtered.length === 0 && (
                <div
                    className="rounded-xl border p-12 text-center"
                    style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                >
                    <p style={{ color: "var(--pw-text-muted)" }}>Nenhuma prop encontrada.</p>
                </div>
            )}

            {/* Props grouped by team */}
            {!loading &&
                teamEntries.map(([teamName, { team_image, props: teamProps }]) => {
                    const isCollapsed = collapsedTeams.has(teamName);
                    return (
                        <div
                            key={teamName}
                            className="rounded-xl border mb-4 overflow-hidden"
                            style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
                        >
                            {/* Team Header */}
                            <button
                                onClick={() => toggleTeam(teamName)}
                                className="w-full flex items-center justify-between px-4 md:px-6 py-3 md:py-4 transition-colors"
                                style={{ backgroundColor: "var(--pw-surface)" }}
                                onMouseEnter={(e) => e.currentTarget.style.backgroundColor = "var(--pw-surface-alt)"}
                                onMouseLeave={(e) => e.currentTarget.style.backgroundColor = "var(--pw-surface)"}
                            >
                                <div className="flex items-center gap-3">
                                    {team_image && (
                                        <img
                                            src={team_image}
                                            alt={teamName}
                                            className="w-8 h-8 object-contain"
                                        />
                                    )}
                                    <span className="font-bold text-lg" style={{ color: "var(--pw-text)" }}>
                                        {teamName}
                                    </span>
                                    <span className="text-sm" style={{ color: "var(--pw-text-muted)" }}>
                                        ({teamProps.length} prop{teamProps.length !== 1 ? "s" : ""})
                                    </span>
                                </div>
                                {isCollapsed ? (
                                    <FiChevronDown className="w-5 h-5" style={{ color: "var(--pw-text-muted)" }} />
                                ) : (
                                    <FiChevronUp className="w-5 h-5" style={{ color: "var(--pw-text-muted)" }} />
                                )}
                            </button>

                            {/* Props no telemóvel: cartões */}
                            {!isCollapsed && <div className="md:hidden">{teamProps.map(renderMobileCard)}</div>}

                            {/* Props Table */}
                            {!isCollapsed && (
                                <div className="hidden md:block overflow-x-auto">
                                    <table className="w-full">
                                        <thead style={{ backgroundColor: "var(--pw-surface-alt)", borderTop: "1px solid var(--pw-border)" }}>
                                            <tr>
                                                {["Jogador", "Stat", "Line", "Media", "Proj.", "Over Rate", "Under Rate", "Over", "Under", "Apostar"].map((header, i) => (
                                                    <th
                                                        key={header}
                                                        className={`px-4 py-3 text-xs font-medium uppercase tracking-wider ${
                                                            i === 0 ? "px-6 text-left" :
                                                            i === 1 ? "text-left" :
                                                            (i === 5 || i === 6) ? "text-center min-w-[130px]" :
                                                            i === 9 ? "px-3 text-center" : "text-center"
                                                        }`}
                                                        style={{ color: "var(--pw-text-muted)" }}
                                                    >
                                                        {header}
                                                    </th>
                                                ))}
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {teamProps.map((prop, idx) => (
                                                <tr
                                                    key={`${prop.player_id}-${prop.market_key}-${idx}`}
                                                    className="transition-colors cursor-pointer"
                                                    style={{ borderTop: "1px solid var(--pw-border)" }}
                                                    onMouseEnter={(e) => e.currentTarget.style.backgroundColor = "var(--pw-hover)"}
                                                    onMouseLeave={(e) => e.currentTarget.style.backgroundColor = "transparent"}
                                                    onClick={() => navigate(`/player/${prop.player_id}?stat=${encodeURIComponent(prop.stat_label)}`)}
                                                >
                                                    {/* Player */}
                                                    <td className="px-6 py-3">
                                                        <div className="flex items-center gap-3">
                                                            <img
                                                                src={prop.player_image || "https://via.placeholder.com/40"}
                                                                alt={prop.player_name}
                                                                className="w-10 h-10 rounded-full object-cover"
                                                            />
                                                            <span className="font-medium" style={{ color: "var(--pw-accent)" }}>
                                                                {prop.player_name}
                                                            </span>
                                                        </div>
                                                    </td>
                                                    {/* Stat */}
                                                    <td className="px-4 py-3">
                                                        <span
                                                            className="inline-block px-2 py-1 rounded text-xs font-medium"
                                                            style={{ backgroundColor: "var(--pw-blue-soft)", color: "var(--pw-blue-text)" }}
                                                        >
                                                            {prop.stat_label}
                                                        </span>
                                                        <div className="mt-1 flex flex-col items-start gap-1">
                                                            <DvpBadge info={prop.opponent_dvp} stat={prop.stat_label} />
                                                            <BlowoutBadge info={prop.blowout} />
                                                        </div>
                                                    </td>
                                                    {/* Line */}
                                                    <td className="px-4 py-3 text-center font-semibold" style={{ color: "var(--pw-text)" }}>
                                                        <div>{prop.line}</div>
                                                        <LineMoveBadge movement={prop.movement} />
                                                        <OddsCompareButton offers={prop.offers} line={prop.line} />
                                                    </td>
                                                    {/* Avg */}
                                                    <td className="px-4 py-3 text-center font-semibold" style={{ color: "var(--pw-text)" }}>
                                                        {prop.total_games > 0 ? prop.player_avg : <span style={{ color: "var(--pw-text-muted)" }}>N/A</span>}
                                                    </td>
                                                    {/* Projeção */}
                                                    <td className="px-3 py-3 text-center">
                                                        <ProjectionCell projection={prop.projection} />
                                                    </td>
                                                    {/* Over Rate */}
                                                    <td className="px-4 py-3">
                                                        {prop.total_games > 0 ? (
                                                            <div className="flex items-center gap-2">
                                                                <div className="flex-1 rounded-full h-2" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
                                                                    <div
                                                                        className={`${getHitRateColor(prop.hit_rate)} h-2 rounded-full transition-all`}
                                                                        style={{ width: `${prop.hit_rate * 100}%` }}
                                                                    ></div>
                                                                </div>
                                                                <span className="text-sm font-bold whitespace-nowrap" style={{ color: getHitRateTextColor(prop.hit_rate) }}>
                                                                    {(prop.hit_rate * 100).toFixed(0)}%
                                                                </span>
                                                                <span className="text-xs whitespace-nowrap" style={{ color: "var(--pw-text-muted)" }}>
                                                                    ({prop.hits}/{prop.total_games})
                                                                </span>
                                                            </div>
                                                        ) : (
                                                            <span className="text-sm" style={{ color: "var(--pw-text-muted)" }}>Sem dados</span>
                                                        )}
                                                    </td>
                                                    {/* Under Rate */}
                                                    <td className="px-4 py-3">
                                                        {prop.total_games > 0 ? (
                                                            <div className="flex items-center gap-2">
                                                                <div className="flex-1 rounded-full h-2" style={{ backgroundColor: "var(--pw-progress-bg)" }}>
                                                                    <div
                                                                        className={`${getHitRateColor(prop.under_hit_rate)} h-2 rounded-full transition-all`}
                                                                        style={{ width: `${prop.under_hit_rate * 100}%` }}
                                                                    ></div>
                                                                </div>
                                                                <span className="text-sm font-bold whitespace-nowrap" style={{ color: getHitRateTextColor(prop.under_hit_rate) }}>
                                                                    {(prop.under_hit_rate * 100).toFixed(0)}%
                                                                </span>
                                                                <span className="text-xs whitespace-nowrap" style={{ color: "var(--pw-text-muted)" }}>
                                                                    ({prop.under_hits}/{prop.total_games})
                                                                </span>
                                                            </div>
                                                        ) : (
                                                            <span className="text-sm" style={{ color: "var(--pw-text-muted)" }}>Sem dados</span>
                                                        )}
                                                    </td>
                                                    {/* Over Odds */}
                                                    <td className="px-4 py-3 text-center font-medium" style={{ color: "var(--pw-green-text)" }}>
                                                        {formatOdds(prop.over_odds)}
                                                        <OddsMoveArrow now={prop.over_odds} open={prop.movement?.open_over_odds} sameLine={prop.movement?.line_change === 0} />
                                                        {prop.over_book && (
                                                            <div className="mt-0.5"><BookLogo name={prop.over_book} size={14} /></div>
                                                        )}
                                                    </td>
                                                    {/* Under Odds */}
                                                    <td className="px-4 py-3 text-center font-medium" style={{ color: "var(--pw-red-text)" }}>
                                                        {formatOdds(prop.under_odds)}
                                                        <OddsMoveArrow now={prop.under_odds} open={prop.movement?.open_under_odds} sameLine={prop.movement?.line_change === 0} />
                                                        {prop.under_book && (
                                                            <div className="mt-0.5"><BookLogo name={prop.under_book} size={14} /></div>
                                                        )}
                                                    </td>
                                                    {/* Bet Buttons */}
                                                    <td className="px-3 py-3">
                                                        <div className="flex items-center gap-1.5 justify-center">
                                                            {prop.over_odds && (
                                                                <motion.button
                                                                    onClick={(e) => { e.stopPropagation(); handleToggleBet(prop, "over"); }}
                                                                    className="px-2.5 py-1.5 rounded-md text-xs font-bold cursor-pointer"
                                                                    whileHover={{ scale: 1.1 }}
                                                                    whileTap={{ scale: 0.9 }}
                                                                    transition={{ type: "tween", duration: 0.1 }}
                                                                    style={
                                                                        isInSlip(`${prop.player_id}_${prop.market_key}_over`)
                                                                            ? { backgroundColor: "#16a34a", color: "#fff" }
                                                                            : { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)", border: "1px solid var(--pw-green-text)" }
                                                                    }
                                                                >
                                                                    {isInSlip(`${prop.player_id}_${prop.market_key}_over`) ? (
                                                                        <span className="flex items-center gap-1"><FiCheck className="w-3 h-3" /> O</span>
                                                                    ) : (
                                                                        <span className="flex items-center gap-1"><FiPlus className="w-3 h-3" /> O</span>
                                                                    )}
                                                                </motion.button>
                                                            )}
                                                            {prop.under_odds && (
                                                                <motion.button
                                                                    onClick={(e) => { e.stopPropagation(); handleToggleBet(prop, "under"); }}
                                                                    className="px-2.5 py-1.5 rounded-md text-xs font-bold cursor-pointer"
                                                                    whileHover={{ scale: 1.1 }}
                                                                    whileTap={{ scale: 0.9 }}
                                                                    transition={{ type: "tween", duration: 0.1 }}
                                                                    style={
                                                                        isInSlip(`${prop.player_id}_${prop.market_key}_under`)
                                                                            ? { backgroundColor: "#dc2626", color: "#fff" }
                                                                            : { backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)", border: "1px solid var(--pw-red-text)" }
                                                                    }
                                                                >
                                                                    {isInSlip(`${prop.player_id}_${prop.market_key}_under`) ? (
                                                                        <span className="flex items-center gap-1"><FiCheck className="w-3 h-3" /> U</span>
                                                                    ) : (
                                                                        <span className="flex items-center gap-1"><FiPlus className="w-3 h-3" /> U</span>
                                                                    )}
                                                                </motion.button>
                                                            )}
                                                        </div>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                        </div>
                    );
                })}
        </div>
    );
}
