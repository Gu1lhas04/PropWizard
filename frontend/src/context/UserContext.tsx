import type { ReactNode } from "react";
import { useMe } from "../api/session";

/** Mantido por compatibilidade: o utilizador vem agora do React Query (useMe). */
export function UserProvider({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

export function useUser() {
  const { data, isLoading, refetch } = useMe();
  const user = data ?? null;
  return {
    user,
    loading: isLoading,
    isPremium: user?.subscription_tier === "premium",
    refresh: async () => { await refetch(); },
  };
}
