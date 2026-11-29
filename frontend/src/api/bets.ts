/** Apostas: histórico, stats ao vivo e avaliação. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import { balanceKey, betHistoryKey } from "./session";
import type { BetHistoryEntry, LivePlayerStats } from "./types";

export const useBetHistory = (options: { enabled?: boolean; refetchInterval?: number | false } = {}) =>
  useQuery({
    queryKey: betHistoryKey,
    queryFn: ({ signal }) => api<BetHistoryEntry[]>("/bets/history", { signal }),
    enabled: options.enabled ?? true,
    refetchInterval: options.refetchInterval ?? false,
  });

/** Stats ao vivo (cache Redis no backend) para os jogadores/jogos das apostas pendentes. */
export const useLiveStats = (playerIds: number[], gameIds: string[], refetchInterval: number) =>
  useQuery({
    queryKey: ["bets", "live-stats", playerIds.join(","), gameIds.join(",")],
    queryFn: ({ signal }) =>
      api<Record<string, LivePlayerStats>>("/bets/live-stats", {
        signal,
        query: { player_ids: playerIds.join(","), game_ids: gameIds.join(",") },
      }),
    enabled: playerIds.length > 0 && gameIds.length > 0,
    refetchInterval,
  });

/** Pede ao backend para avaliar as apostas pendentes (quando um jogo acaba). */
export function useGradeBets() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api<{ message: string }>("/bets/grade", { method: "POST" }),
    onSettled: () => {
      qc.invalidateQueries({ queryKey: betHistoryKey });
      qc.invalidateQueries({ queryKey: balanceKey });
    },
  });
}
