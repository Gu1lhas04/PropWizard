/** Classificação das apostas simuladas, nome público e ligas entre amigos. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import { meKey } from "./session";
import type { LeaderboardResponse, LeagueDetail, LeagueSummary } from "./types";

export type Period = "7d" | "30d" | "all";
const leaguesKey = ["leagues"] as const;

export const useLeaderboard = (period: Period, enabled = true) =>
  useQuery({
    queryKey: ["leaderboard", period],
    queryFn: ({ signal }) => api<LeaderboardResponse>("/leaderboard", { signal, query: { period } }),
    staleTime: 60_000,
    enabled,
  });

export const useMyLeagues = (enabled = true) =>
  useQuery({
    queryKey: leaguesKey,
    queryFn: ({ signal }) => api<LeagueSummary[]>("/leagues", { signal }),
    staleTime: 15_000,
    refetchOnMount: "always",
    enabled,
  });

export const useLeague = (id: number | null, period: Period) =>
  useQuery({
    queryKey: [...leaguesKey, id, period],
    queryFn: ({ signal }) => api<LeagueDetail>(`/leagues/${id}`, { signal, query: { period } }),
    staleTime: 15_000,
    enabled: id !== null,
  });

export function useSetUsername() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (username: string) => api<{ username: string }>("/profile/username", { method: "PUT", body: { username } }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: meKey });
      qc.invalidateQueries({ queryKey: ["leaderboard"] });
    },
  });
}

function useLeagueMutation<TVars>(fn: (vars: TVars) => Promise<LeagueSummary | void>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries({ queryKey: leaguesKey }),
  });
}

export const useCreateLeague = () =>
  useLeagueMutation((name: string) => api<LeagueSummary>("/leagues", { method: "POST", body: { name } }));

export const useJoinLeague = () =>
  useLeagueMutation((code: string) => api<LeagueSummary>("/leagues/join", { method: "POST", body: { code } }));

export const useLeaveLeague = () =>
  useLeagueMutation((id: number) => api<void>(`/leagues/${id}/membership`, { method: "DELETE" }));
