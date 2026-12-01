/** Alertas no Telegram: estado, ligar/desligar, preferências e teste. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import type { TelegramPrefs, TelegramStatus } from "./types";

export const telegramKey = ["telegram"] as const;

export const useTelegramStatus = (options: { refetchInterval?: number | false } = {}) =>
  useQuery({
    queryKey: telegramKey,
    queryFn: ({ signal }) => api<TelegramStatus>("/telegram", { signal }),
    refetchInterval: options.refetchInterval ?? false,
  });

function useTelegramMutation<TVars = void>(fn: (vars: TVars) => Promise<TelegramStatus>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: (status) => qc.setQueryData(telegramKey, status),
  });
}

export const useTelegramLink = () =>
  useMutation({ mutationFn: () => api<{ url: string }>("/telegram/link", { method: "POST" }) });

export const useTelegramUnlink = () =>
  useTelegramMutation(() => api<TelegramStatus>("/telegram/link", { method: "DELETE" }));

export const useTelegramPrefs = () =>
  useTelegramMutation((prefs: TelegramPrefs) => api<TelegramStatus>("/telegram/prefs", { method: "PUT", body: prefs }));

export const useTelegramTest = () =>
  useTelegramMutation(() => api<TelegramStatus>("/telegram/test", { method: "POST" }));
