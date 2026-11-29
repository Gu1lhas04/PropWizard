/** Sessão do utilizador e carteira. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, type Schemas } from "./client";
import type { PlaceBetResponse, User } from "./types";

export const meKey = ["me"] as const;
export const balanceKey = ["wallet", "balance"] as const;
export const betHistoryKey = ["bets", "history"] as const;

/** Utilizador autenticado (null se não houver sessão). */
export const useMe = () =>
  useQuery({
    queryKey: meKey,
    queryFn: async ({ signal }) => {
      try {
        return await api<User>("/api/auth/me", { signal });
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        throw e;
      }
    },
    staleTime: 5 * 60_000,
  });

export const useBalance = (enabled = true) =>
  useQuery({
    queryKey: balanceKey,
    queryFn: ({ signal }) => api<{ balance: number }>("/wallet/balance", { signal }).then((d) => d.balance),
    refetchInterval: 60_000,
    enabled,
  });

export type PlaceBetBody = Schemas["PlaceBetSchema"];

export function usePlaceBet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: PlaceBetBody) => api<PlaceBetResponse>("/bets/place", { method: "POST", body }),
    onSuccess: (data) => {
      qc.setQueryData(balanceKey, data.new_balance);
      qc.invalidateQueries({ queryKey: ["bets"] });
    },
  });
}


type Credentials = Schemas["UserLogin"];

export function useLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Credentials) =>
      api<{ id: number; email: string }>("/api/auth/email/login", { method: "POST", body }),
    // dados de outra sessão (ou o "sem sessão" em cache) deixam de valer.
    // resetQueries e não clear(): os providers no topo da app continuam ligados às mesmas queries
    onSuccess: () => qc.resetQueries(),
  });
}

export const useRegister = () =>
  useMutation({
    mutationFn: (body: Schemas["UserRegister"]) =>
      api<{ message: string }>("/api/auth/email/register", { method: "POST", body }),
  });

export function useLogout() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api<{ message: string }>("/api/auth/logout", { method: "POST" }),
    onSettled: () => qc.resetQueries(),
  });
}
