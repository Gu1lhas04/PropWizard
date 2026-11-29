/**
 * Hooks de dados (TanStack Query). Cada pedido ao backend tem aqui um hook;
 * os componentes não fazem fetch diretamente.
 *
 * - pedidos iguais em vários componentes são feitos uma só vez (mesma queryKey)
 * - polling com refetchInterval em vez de setInterval
 * - cache: voltar a uma página mostra os dados logo
 */
import { useQuery } from "@tanstack/react-query";
import { api, type Schemas } from "./client";
import type { Player } from "../components/PlayerCard";
import type {
  GameInfo, TeamDetails, TeamSummary,
  BlowoutBenchData, BlowoutRiskData, DefZoneResponse, DominoData, H2HData, LineupsResponse, RotationData, ShotZoneResponse,
} from "./types";

type Id = number | string;

/** Zonas de lançamento: a NBA pode demorar (503) — tentar 3x com 6s e 12s de espera. */
const zoneRetry = {
  retry: 2,
  retryDelay: (attempt: number) => 6000 + attempt * 6000,
};

// ── Jogadores ──────────────────────────────────────────────────────────────
export const useRotationPredictor = (playerId: Id) =>
  useQuery({
    queryKey: ["player", playerId, "rotation-predictor"],
    queryFn: ({ signal }) => api<RotationData>(`/stats/player/${playerId}/rotation-predictor`, { signal }),
  });

export const useBlowoutBench = (playerId: Id) =>
  useQuery({
    queryKey: ["player", playerId, "blowout-bench"],
    queryFn: ({ signal }) => api<BlowoutBenchData>(`/stats/player/${playerId}/blowout-bench`, { signal }),
  });

export const useDominoEffect = (playerId: Id) =>
  useQuery({
    queryKey: ["player", playerId, "domino-effect"],
    queryFn: ({ signal }) => api<DominoData>(`/stats/player/${playerId}/domino-effect`, { signal }),
  });

export const useShotZones = (playerId: Id) =>
  useQuery({
    queryKey: ["player", playerId, "shot-zones"],
    queryFn: ({ signal }) => api<ShotZoneResponse>(`/stats/player/${playerId}/shot-zones`, { signal }),
    staleTime: 60 * 60_000,
    ...zoneRetry,
  });

export const useDefensiveZones = (playerId: Id) =>
  useQuery({
    queryKey: ["player", playerId, "opponent-defensive-zones"],
    queryFn: ({ signal }) =>
      api<DefZoneResponse>(`/stats/player/${playerId}/opponent-defensive-zones`, { signal }),
    staleTime: 60 * 60_000,
    ...zoneRetry,
  });

// ── Jogos ──────────────────────────────────────────────────────────────────
export const useBlowoutRisk = (gameId: Id) =>
  useQuery({
    queryKey: ["game", String(gameId), "blowout-risk"],
    queryFn: ({ signal }) => api<BlowoutRiskData>(`/games/${gameId}/blowout-risk`, { signal }),
  });

export const useHeadToHead = (gameId: Id) =>
  useQuery({
    queryKey: ["game", String(gameId), "head-to-head"],
    queryFn: ({ signal }) => api<H2HData>(`/games/${gameId}/head-to-head`, { signal }),
  });

// ── Props ──────────────────────────────────────────────────────────────────
export type PropAnalysis = Schemas["PropAnalysis"];

/** Análise de props (premium). lookback: 10, 20 ou 0 (época); teamId opcional. */
export const usePropsAnalysis = (
  params: { lookback?: number; teamId?: number | null } = {},
  options: { enabled?: boolean } = {},
) =>
  useQuery({
    queryKey: ["props", "analysis", params.lookback ?? null, params.teamId ?? null],
    queryFn: ({ signal }) =>
      api<PropAnalysis[]>("/props/analysis", {
        signal,
        query: { lookback: params.lookback, team_id: params.teamId ?? undefined },
      }),
    staleTime: 5 * 60_000,
    enabled: options.enabled ?? true,
  });

/** Lineups (scraping da Rotowire, em cache no backend). */
export const useLineups = (gameId: Id, enabled = true) =>
  useQuery({
    queryKey: ["game", String(gameId), "lineups"],
    queryFn: ({ signal }) => api<LineupsResponse>(`/games/${gameId}/lineups`, { signal }),
    staleTime: 5 * 60_000,
    enabled,
  });

export const useGameInfo = (gameId: Id | undefined) =>
  useQuery({
    queryKey: ["game", String(gameId), "info"],
    queryFn: ({ signal }) => api<GameInfo>(`/games/${gameId}/info`, { signal }),
    enabled: !!gameId,
  });

// ── Equipas ────────────────────────────────────────────────────────────────
export const useTeams = () =>
  useQuery({
    queryKey: ["teams"],
    queryFn: ({ signal }) => api<TeamSummary[]>("/teams/", { signal }),
    staleTime: 10 * 60_000,
  });

export const useTeam = (teamId: Id | undefined) =>
  useQuery({
    queryKey: ["team", String(teamId)],
    queryFn: ({ signal }) => api<TeamDetails>(`/teams/${teamId}`, { signal }),
    enabled: !!teamId,
  });

// ── Jogador (perfil) ───────────────────────────────────────────────────────
export const usePlayer = (playerId: Id | undefined) =>
  useQuery({
    queryKey: ["player", String(playerId)],
    queryFn: ({ signal }) => api<Player>(`/players/${playerId}`, { signal }),
    enabled: !!playerId,
  });
