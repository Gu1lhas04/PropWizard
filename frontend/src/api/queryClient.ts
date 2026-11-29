import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "./client";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,           // dados com menos de 30s não voltam a ser pedidos
      refetchOnWindowFocus: false,
      // não repetir pedidos que falharam por causa do utilizador (401/403/404/422)
      retry: (failureCount, error) =>
        !(error instanceof ApiError && error.status >= 400 && error.status < 500) && failureCount < 2,
    },
  },
});
