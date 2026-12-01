import React, { useMemo, useState } from "react";
import { usePropsAnalysis } from "../../api/queries";
import type { BlowoutInfo, DvpInfo, Projection } from "../../api/types";
import { EvBadge } from "../ProjectionBadge";
import { bestEv, projectionTitle } from "../../lib/projection";
import { BlowoutBadge } from "../BlowoutBadge";
import { DvpBadge } from "../DvpBadge";
import { BookLogo } from "../BookLogo";
import { FiChevronLeft, FiChevronRight } from "react-icons/fi";

interface PropItem {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_name: string;
  team_image: string | null;
  stat_label: string;
  market_key: string;
  line: number;
  hit_rate: number;
  hits: number;
  total_games: number;
  player_avg: number;
  over_odds: number | null;
  under_odds: number | null;
  over_book?: string | null;
  blowout?: BlowoutInfo | null;
  projection?: Projection | null;
  under_book?: string | null;
  opponent_dvp?: DvpInfo | null;
}

interface TopPropsProps {
  homeTeamId: number;
  visitorTeamId: number;
}

function hitRateColor(rate: number): string {
  if (rate >= 0.7) return "text-green-600";
  if (rate >= 0.5) return "text-yellow-600";
  return "text-red-500";
}

function hitRateBg(rate: number): string {
  if (rate >= 0.7) return "bg-green-50 border-green-200";
  if (rate >= 0.5) return "bg-yellow-50 border-yellow-200";
  return "bg-red-50 border-red-200";
}

const TopProps: React.FC<TopPropsProps> = ({ homeTeamId, visitorTeamId }) => {
  const home = usePropsAnalysis({ teamId: homeTeamId });
  const visitor = usePropsAnalysis({ teamId: visitorTeamId });
  const [index, setIndex] = useState(0);
  const loading = home.isLoading || visitor.isLoading;

  // As duas equipas juntas, ordenadas por hit rate (top 20)
  const props: PropItem[] = useMemo(
    () => [...(home.data ?? []), ...(visitor.data ?? [])].sort((a, b) => b.hit_rate - a.hit_rate).slice(0, 20),
    [home.data, visitor.data],
  );

  if (loading) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        <div className="animate-pulse space-y-3">
          <div className="h-4 bg-gray-200 rounded w-1/3"></div>
          <div className="h-24 bg-gray-100 rounded"></div>
        </div>
      </div>
    );
  }

  if (props.length === 0) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6 text-center text-gray-400 text-sm">
        Sem props disponíveis para este jogo.
      </div>
    );
  }

  const current = props[index];
  const isOver = current.player_avg >= current.line;
  const recommendation = isOver ? "OVER" : "UNDER";
  const recOdds = isOver ? current.over_odds : current.under_odds;
  const recBook = isOver ? current.over_book : current.under_book;

  const prev = () => setIndex((i) => (i === 0 ? props.length - 1 : i - 1));
  const next = () => setIndex((i) => (i === props.length - 1 ? 0 : i + 1));

  const playerImg =
    current.player_image ||
    `https://ui-avatars.com/api/?name=${encodeURIComponent(current.player_name)}&background=random&size=64&bold=true`;

  return (
    <div className="rounded-xl border border-gray-200 bg-white overflow-hidden shadow-sm">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-200 bg-gradient-to-r from-gray-50 to-gray-100 flex items-center justify-between">
        <h3 className="text-sm font-black text-gray-800 uppercase tracking-wide">
          Top Props
        </h3>
        <span className="text-xs text-gray-400 font-medium">
          {index + 1}/{props.length}
        </span>
      </div>

      {/* Card content */}
      <div className="p-4">
        {/* Player info */}
        <div className="flex items-center gap-3 mb-4">
          <img
            src={playerImg}
            alt={current.player_name}
            className="w-12 h-12 rounded-full object-cover border-2 border-gray-100"
            onError={(e) => {
              (e.target as HTMLImageElement).src = `https://ui-avatars.com/api/?name=${encodeURIComponent(
                current.player_name
              )}&background=random&size=64&bold=true`;
            }}
          />
          <div className="flex-1 min-w-0">
            <h4 className="font-bold text-gray-900 text-sm truncate">{current.player_name}</h4>
            <p className="text-xs text-gray-500 truncate">{current.team_name}</p>
          </div>
        </div>

        {/* Stat + line */}
        <div className={`rounded-lg border p-3 mb-3 ${hitRateBg(current.hit_rate)}`}>
          <div className="flex items-center justify-between mb-1">
            <span className="flex items-center gap-2">
              <span className="text-xs font-bold text-gray-600 uppercase">{current.stat_label}</span>
              <DvpBadge info={current.opponent_dvp} stat={current.stat_label} />
              <BlowoutBadge info={current.blowout} />
              {(() => { const ev = bestEv(current.projection); return ev ? <EvBadge side={ev.side} ev={ev.ev} /> : null; })()}
            </span>
            <span className={`text-lg font-black ${hitRateColor(current.hit_rate)}`}>
              {(current.hit_rate * 100).toFixed(0)}%
            </span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-600">
              Linha: <span className="font-bold text-gray-900">{current.line}</span>
            </span>
            <span className="text-gray-600">
              Média: <span className="font-bold text-gray-900">{current.player_avg}</span>
            </span>
            {current.projection && (
              <span className="text-gray-600" title={projectionTitle(current.projection)}>
                Proj.: <span className="font-bold text-gray-900">{current.projection.value}</span>
              </span>
            )}
          </div>
          <div className="text-xs text-gray-400 mt-1">
            {current.hits}/{current.total_games} jogos acima da linha
          </div>
        </div>

        {/* Recommendation */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span
              className={`text-xs font-bold px-2 py-1 rounded-full ${
                isOver
                  ? "bg-green-100 text-green-700"
                  : "bg-red-100 text-red-700"
              }`}
            >
              {recommendation}
            </span>
            {recOdds && (
              <span className="text-xs text-gray-500 font-medium">
                @ {recOdds.toFixed(2)}{recBook && <BookLogo name={recBook} size={14} className="ml-1" />}
              </span>
            )}
          </div>

          {/* Navigation arrows */}
          <div className="flex items-center gap-1">
            <button
              onClick={prev}
              className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-100 transition-colors text-gray-500 hover:text-gray-700"
            >
              <FiChevronLeft size={16} />
            </button>
            <button
              onClick={next}
              className="p-1.5 rounded-lg border border-gray-200 hover:bg-gray-100 transition-colors text-gray-500 hover:text-gray-700"
            >
              <FiChevronRight size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TopProps;
