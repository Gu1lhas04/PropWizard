/**
 * Hooks de dados (TanStack Query). Cada pedido ao backend tem aqui um hook;
 * os componentes não fazem fetch diretamente.
 *
 * - pedidos iguais em vários componentes são feitos uma só vez (mesma queryKey)
 * - polling com refetchInterval em vez de setInterval
 * - cache: voltar a uma página mostra os dados logo
 */
import { keepPreviousData, useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Schemas } from "./client";
import type { Player } from "../components/PlayerCard";
import type {
  DvpPosition, DvpResponse, StandingsResponse, TeamDefenseResponse,
  GameBoxscore, GameInfo, PlayByPlayAction, PlayerHistoryData, Shot, PlayerListEntry, PlayerPropsData, Teammate, ScheduleGame, SearchPlayer, SearchTeam, TeamDetails, TeamSummary,
  BlowoutBenchData, BlowoutRiskData, DefZoneResponse, DominoData, H2HData, LineupsResponse, RotationData, ShotZoneResponse,
  PickRecord,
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

export const PLAYERS_PAGE_SIZE = 20;

/** Lista de jogadores paginada ("carregar mais"), opcionalmente filtrada por letra. */
export const usePlayersList = (letter: string | null) =>
  useInfiniteQuery({
    queryKey: ["players", "list", letter],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) =>
      api<PlayerListEntry[]>("/players/", {
        signal,
        query: { skip: pageParam, limit: PLAYERS_PAGE_SIZE, letter: letter ?? undefined },
      }),
    getNextPageParam: (lastPage, allPages) =>
      lastPage.length < PLAYERS_PAGE_SIZE ? undefined : allPages.length * PLAYERS_PAGE_SIZE,
    staleTime: 10 * 60_000,
  });

// ── Pesquisa ───────────────────────────────────────────────────────────────
export const useSearch = (query: string) =>
  useQuery({
    queryKey: ["search", query],
    queryFn: async ({ signal }) => {
      const [players, teams] = await Promise.all([
        api<SearchPlayer[]>("/api/search/players", { signal, query: { query } }),
        api<SearchTeam[]>("/api/search/teams", { signal, query: { query } }),
      ]);
      return { players, teams };
    },
    enabled: query.length > 0,
    placeholderData: keepPreviousData,  // manter os resultados anteriores enquanto escreve
    staleTime: 5 * 60_000,
  });

// ── Calendário / placar ────────────────────────────────────────────────────
/** Placar ao vivo de hoje (cache Redis no backend, atualizada a cada 10s pelo worker). */
export const useLiveScoreboard = (refetchInterval: number | false = false, enabled = true) =>
  useQuery({
    queryKey: ["live-scoreboard"],
    queryFn: ({ signal }) => api<{ games: ScheduleGame[] }>("/live-scoreboard", { signal }).then((d) => d.games ?? []),
    staleTime: 5_000,
    refetchInterval,
    enabled,
  });

/** Jogos da BD: de um dia (YYYY-MM-DD, calendário de Lisboa) ou, sem data, os próximos. */
export const useGamesList = (dateStr?: string, enabled = true) =>
  useQuery({
    queryKey: ["games", dateStr ?? "upcoming"],
    queryFn: ({ signal }) => api<ScheduleGame[]>("/games/", { signal, query: { date_str: dateStr } }),
    enabled,
  });

/** Odds atuais de um jogador, por mercado. */
export const usePlayerProps = (playerId: Id) =>
  useQuery({
    queryKey: ["player", String(playerId), "props"],
    queryFn: ({ signal }) => api<PlayerPropsData>(`/props/player/${playerId}`, { signal }),
  });

export const useTeammates = (playerId: Id) =>
  useQuery({
    queryKey: ["player", String(playerId), "teammates"],
    queryFn: ({ signal }) => api<Teammate[]>(`/players/${playerId}/teammates`, { signal }),
    staleTime: 5 * 60_000,
  });

interface HistoryFilters {
  limit: number;
  opponent?: string;
  withoutTeammateIds?: number[];
  withTeammateIds?: number[];
  refreshTrigger?: number;
}

// O worker vai buscar os gamelogs (fila a cada 3s, até 3 tentativas) — esperar até ~45s
export const MAX_HISTORY_RETRIES = 15;

/** Histórico de jogos do jogador com filtros (filtros por colegas são premium).
 *  syncGaveUp: o backend continuou sem gamelogs depois das tentativas. */
export function usePlayerHistory(playerId: Id, f: HistoryFilters) {
  const queryKey = ["player", String(playerId), "history", f];
  const qc = useQueryClient();
  const result = useQuery({
    queryKey,
    queryFn: ({ signal }) =>
      api<PlayerHistoryData>(`/stats/player/${playerId}/history`, {
        signal,
        query: {
          limit: f.limit,
          opponent: f.opponent || undefined,
          without_teammate_ids: f.withoutTeammateIds,
          with_teammate_ids: f.withTeammateIds,
        },
      }),
    // ao mudar filtros, manter os dados anteriores do MESMO jogador enquanto carrega
    placeholderData: (prev, prevQuery) => (prevQuery?.queryKey[1] === String(playerId) ? prev : undefined),
    // o worker ainda não trouxe a época completa → voltar a pedir de 3 em 3s
    // (mostra-se o que já há entretanto; até MAX_HISTORY_RETRIES)
    refetchInterval: (query) =>
      query.state.data?.fetching && query.state.dataUpdateCount <= MAX_HISTORY_RETRIES ? 3000 : false,
  });
  const updates = qc.getQueryState(queryKey)?.dataUpdateCount ?? 0;
  return { ...result, syncGaveUp: updates > MAX_HISTORY_RETRIES };
}

// ── Jogo ao vivo ───────────────────────────────────────────────────────────
const LIVE_GAME_REFRESH_MS = 30_000;

/** Boxscore (cache Redis do worker). Faz refresh a cada 30s até o jogo acabar. */
export const useBoxscore = (gameId: Id | undefined) =>
  useQuery({
    queryKey: ["game", String(gameId), "boxscore"],
    queryFn: ({ signal }) => api<GameBoxscore>(`/games/${gameId}/boxscore`, { signal }),
    enabled: !!gameId,
    refetchInterval: (query) =>
      (query.state.data?.status ?? "").toLowerCase().startsWith("final") ? false : LIVE_GAME_REFRESH_MS,
  });

export const useShots = (gameId: Id | undefined, refetchInterval: number | false) =>
  useQuery({
    queryKey: ["game", String(gameId), "shots"],
    queryFn: ({ signal }) => api<Shot[]>(`/games/${gameId}/shots`, { signal }),
    enabled: !!gameId,
    refetchInterval,
  });

export const usePlayByPlay = (gameId: Id | undefined, refetchInterval: number | false) =>
  useQuery({
    queryKey: ["game", String(gameId), "playbyplay"],
    queryFn: ({ signal }) =>
      api<{ plays: PlayByPlayAction[] }>(`/games/${gameId}/playbyplay`, { signal }).then((d) => d.plays ?? []),
    enabled: !!gameId,
    refetchInterval,
  });

// ── Rankings ───────────────────────────────────────────────────────────────
export const useStandings = () =>
  useQuery({
    queryKey: ["rankings", "standings"],
    queryFn: ({ signal }) => api<StandingsResponse>("/rankings/standings", { signal }),
    staleTime: 10 * 60_000,
  });

export const useTeamDefense = () =>
  useQuery({
    queryKey: ["rankings", "team-defense"],
    queryFn: ({ signal }) => api<TeamDefenseResponse>("/rankings/team-defense", { signal }),
    staleTime: 10 * 60_000,
  });

export const useDefenseVsPosition = (position: DvpPosition) =>
  useQuery({
    queryKey: ["rankings", "dvp", position],
    queryFn: ({ signal }) =>
      api<DvpResponse>("/rankings/defense-vs-position", { signal, query: { position } }),
    staleTime: 10 * 60_000,
    placeholderData: keepPreviousData,
  });

/** Historial das recomendações (props com >= 80% guardadas antes do jogo e corrigidas depois). */
export const usePickRecord = (period: "7d" | "30d" | "all", kind: "hit" | "ev" | "all" = "hit") =>
  useQuery({
    queryKey: ["props", "record", period, kind],
    queryFn: ({ signal }) => api<PickRecord>("/props/record", { signal, query: { period, kind } }),
    staleTime: 5 * 60_000,
  });
