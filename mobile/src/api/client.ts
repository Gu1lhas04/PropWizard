import AsyncStorage from "@react-native-async-storage/async-storage";

export const API_BASE = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8082";

const SESSION_COOKIE_KEY = "pw_token_cookie";

// ─── Cookie management ────────────────────────────────────────────────────────

export async function saveSessionCookie(cookie: string): Promise<void> {
  await AsyncStorage.setItem(SESSION_COOKIE_KEY, cookie);
}

export async function getSessionCookie(): Promise<string | null> {
  return AsyncStorage.getItem(SESSION_COOKIE_KEY);
}

export async function clearSessionCookie(): Promise<void> {
  await AsyncStorage.removeItem(SESSION_COOKIE_KEY);
}

// ─── Base fetch with cookie header ───────────────────────────────────────────

async function apiFetch(path: string, options: RequestInit = {}, timeoutMs = 10000): Promise<Response> {
  const cookie = await getSessionCookie();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (cookie) {
    headers["Cookie"] = cookie;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }

  // Capture Set-Cookie header from response (React Native exposes it)
  const setCookie = res.headers.get("set-cookie");
  if (setCookie) {
    // Extract the session= portion
    const match = setCookie.match(/(token=[^;]+)/i);
    if (match) {
      await saveSessionCookie(match[1]);
    }
  }

  return res;
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

export interface LoginPayload {
  email: string;
  password: string;
}

export interface UserInfo {
  id: number;
  email: string;
}

export async function apiLogin(payload: LoginPayload): Promise<UserInfo> {
  const res = await apiFetch("/api/auth/email/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Login failed" }));
    throw new Error(err.detail ?? "Login failed");
  }
  return res.json();
}

export async function apiRegister(payload: LoginPayload): Promise<void> {
  const res = await apiFetch("/api/auth/email/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Registration failed" }));
    throw new Error(err.detail ?? "Registration failed");
  }
}

export async function apiLogout(): Promise<void> {
  await apiFetch("/api/auth/logout", { method: "POST" });
  await clearSessionCookie();
}

export async function apiGetMe(): Promise<UserInfo | null> {
  try {
    const res = await apiFetch("/api/auth/me");
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

// ─── Wallet ───────────────────────────────────────────────────────────────────

export interface WalletBalance {
  balance: number;
}

export async function apiGetBalance(): Promise<WalletBalance> {
  const res = await apiFetch("/wallet/balance");
  if (!res.ok) throw new Error("Failed to fetch balance");
  return res.json();
}

export interface BetItem {
  player_id: number;
  player_name: string;
  stat_key: string;
  stat_label: string;
  line: number;
  selection: string;
  odds: number;
  game_date: string | null;
  opponent_team_id: number | null;
  opponent_team_name: string | null;
  game_id: string | null;
}

export interface PlaceBetPayload {
  wager: number;
  items: BetItem[];
}

export interface PlaceBetResult {
  new_balance: number;
}

export async function apiPlaceBet(payload: PlaceBetPayload): Promise<PlaceBetResult> {
  const res = await apiFetch("/bets/place", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to place bet" }));
    throw new Error(err.detail ?? "Failed to place bet");
  }
  return res.json();
}

// ─── Games ────────────────────────────────────────────────────────────────────

export interface Game {
  id: number;
  nba_game_id: string;
  game_date: string;
  home_team: string;
  home_team_tricode?: string;
  visitor_team: string;
  visitor_team_tricode?: string;
  home_team_image: string;
  visitor_team_image: string;
  status: string;
  game_status_id?: number;
  live_period?: number;
  live_clock?: string;
  home_score: number | null;
  visitor_score: number | null;
}

export async function apiGetGames(): Promise<Game[]> {
  const res = await fetch(`${API_BASE}/games/`);
  if (!res.ok) throw new Error("Failed to fetch games");
  return res.json();
}

export async function apiGetLiveScoreboard(): Promise<{ games: Game[] }> {
  const res = await fetch(`${API_BASE}/live-scoreboard`);
  if (!res.ok) throw new Error("Failed to fetch live scoreboard");
  return res.json();
}

export interface GameInfo {
  id: number;
  nba_game_id: string;
  game_date: string;
  status: string;
  home_team_id: number;
  home_team_name: string;
  home_team_image: string | null;
  visitor_team_id: number;
  visitor_team_name: string;
  visitor_team_image: string | null;
  home_score: number | null;
  visitor_score: number | null;
}

export async function apiGetGameInfo(gameId: number): Promise<GameInfo> {
  const res = await fetch(`${API_BASE}/games/${gameId}/info`);
  if (!res.ok) throw new Error("Failed to fetch game info");
  return res.json();
}

export interface H2HTeam {
  id: number;
  name: string;
  image: string | null;
  wins: number;
  avg_score: number;
}

export interface H2HGame {
  game_date: string;
  home_team: string;
  home_score: number;
  visitor_team: string;
  visitor_score: number;
}

export interface HeadToHead {
  home_team: H2HTeam;
  visitor_team: H2HTeam;
  games_played: number;
  recent_games: H2HGame[];
}

export async function apiGetHeadToHead(gameId: number): Promise<HeadToHead> {
  const res = await fetch(`${API_BASE}/games/${gameId}/head-to-head`);
  if (!res.ok) throw new Error("Failed to fetch head to head");
  return res.json();
}

export interface GameTopProp {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_name: string;
  stat_label: string;
  line: number;
  hit_rate: number;
  hits: number;
  total_games: number;
  player_avg: number;
  over_odds: number | null;
  under_odds: number | null;
}

export async function apiGetGameTopProps(gameId: number): Promise<GameTopProp[]> {
  const res = await fetch(`${API_BASE}/games/${gameId}/top-props`);
  if (!res.ok) throw new Error("Failed to fetch top props");
  return res.json();
}

// ─── Props ────────────────────────────────────────────────────────────────────

export interface PropAnalysis {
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
  opponent_team: string | null;
  opponent_team_id: number | null;
  opponent_image: string | null;
  game_date: string | null;
  game_datetime: string | null;
  game_id: string | null;
  is_home: boolean | null;
}

export async function apiGetPropsAnalysis(lookback = 10, teamId?: number): Promise<PropAnalysis[]> {
  let url = `${API_BASE}/props/analysis?lookback=${lookback}`;
  if (teamId) url += `&team_id=${teamId}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error("Failed to fetch props analysis");
  return res.json();
}

// ─── Teams ────────────────────────────────────────────────────────────────────

export interface Team {
  id: number;
  name: string;
  image: string | null;
}

export async function apiGetTeams(): Promise<Team[]> {
  const res = await fetch(`${API_BASE}/teams/`);
  if (!res.ok) throw new Error("Failed to fetch teams");
  return res.json();
}

// ─── Player ───────────────────────────────────────────────────────────────────

export interface PlayerStats {
  id: number;
  full_name: string;
  team_name: string;
  team_image: string | null;
  position: string;
  jersey_number: string;
  headshot_url: string | null;
  stats: Record<string, number>;
  game_logs: GameLog[];
}

export interface GameLog {
  game_date: string;
  opponent: string;
  pts: number;
  reb: number;
  ast: number;
  fg3m: number;
  blk: number;
  stl: number;
  min: number;
}

export async function apiGetPlayer(playerId: number): Promise<PlayerStats> {
  const res = await fetch(`${API_BASE}/players/${playerId}`);
  if (!res.ok) throw new Error("Failed to fetch player");
  return res.json();
}

// ─── Bets History ─────────────────────────────────────────────────────────────

export interface BetHistoryItem {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_abbr: string;
  team_image: string | null;
  opponent: string;
  opponent_image: string | null;
  stat_key: string;
  stat: string;
  line: number;
  selection: string;
  odds: number;
  game_id: string | null;
  game_date: string | null;
  result: string | null;
}

export interface BetHistory {
  id: number;
  status: string;
  wager: number;
  odds: number;
  payout: number;
  created_at: string;
  items: BetHistoryItem[];
}

export async function apiGetBetHistory(): Promise<BetHistory[]> {
  const res = await apiFetch("/bets/history");
  if (!res.ok) throw new Error("Failed to fetch bet history");
  return res.json();
}

export async function apiGetLiveStats(playerIds: number[], gameIds: string[]): Promise<Record<string, any>> {
  const params = new URLSearchParams({
    player_ids: playerIds.join(","),
    game_ids: gameIds.join(","),
  });
  const res = await fetch(`${API_BASE}/bets/live-stats?${params}`);
  if (!res.ok) throw new Error("Failed to fetch live stats");
  return res.json();
}

export async function apiGradeBets(): Promise<void> {
  await apiFetch("/bets/grade", { method: "POST" });
}


// ─── Shot chart ───────────────────────────────────────────────────────────────

export interface ShotData {
  personId: number;
  playerName: string;
  teamId: number;
  x: number;
  y: number;
  shotResult: string;
  actionType: string;
  subType: string;
}

export async function apiGetShots(gameId: number): Promise<ShotData[]> {
  const res = await fetch(`${API_BASE}/games/${gameId}/shots`);
  if (!res.ok) return [];
  return res.json();
}
