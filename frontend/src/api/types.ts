/** Formas das respostas do backend usadas pelo frontend. */

export interface FactorDetail {
  score: number;
  [key: string]: number;
}

export interface BlowoutRiskData {
  game_id: number;
  home_team: { id: number; name: string; image: string | null };
  visitor_team: { id: number; name: string; image: string | null };
  blowout_risk_pct: number;
  risk_label: string;
  factors: {
    win_pct_gap: FactorDetail & { home_win_pct: number; visitor_win_pct: number };
    blowout_history: FactorDetail & { fav_blowout_win_pct: number; dog_blowout_loss_pct: number };
    net_ppg_gap: FactorDetail & { home_net_ppg: number; visitor_net_ppg: number };
    home_advantage: FactorDetail & { home_margin_home: number; visitor_margin_away: number };
    recent_form: FactorDetail & { home_last10_pct: number; visitor_last10_pct: number };
  };
  avg_margin: number;
  sample_size: number;
}

export interface RotationData {
  player_id: number;
  player_name: string;
  predicted_min: number;
  trend: "up" | "down" | "stable";
  last_5_avg: number;
  last_10_avg: number;
  season_avg: number;
  vs_opponent_avg: number | null;
  vs_opponent_games: number;
  next_opponent: string | null;
}

export interface Beneficiary {
  id: number;
  name: string;
  image: string | null;
  normal_min: number;
  blowout_min: number;
  delta: number;
}

export interface BlowoutBenchData {
  player_id: number;
  player_name: string;
  normal_games: { count: number; avg_min: number };
  blowout_games: { count: number; avg_min: number };
  min_delta: number;
  risk_label: string;
  bench_beneficiaries: Beneficiary[];
}

export interface StatBlock {
  pts: number;
  ast: number;
  reb: number;
  fga: number;
  min: number;
}

export interface TeammateData {
  id: number;
  name: string;
  image: string;
  position: string | null;
  is_next_man_up: boolean;
  with_star: StatBlock;
  without_star: StatBlock;
  delta: StatBlock;
  delta_pct: StatBlock;
  games_with: number;
  games_without: number;
}

export interface DominoData {
  star_player: {
    id: number;
    name: string;
    image: string;
    position: string | null;
  };
  sample_size: {
    games_with: number;
    games_without: number;
  };
  teammates: TeammateData[];
}

export interface ZoneData {
  zone: string;
  attempts: number;
  made: number;
  points: number;
  fg_pct: number;
}

export interface ShotZoneResponse {
  player_id: number;
  zones: ZoneData[];
}

export interface DefZoneResponse {
  team_id: number;
  team_name: string;
  zones: ZoneData[];
}

export interface User {
  id: number;
  email: string;
  subscription_tier: "free" | "premium";
  subscription_expires_at: string | null;
}

export interface PlaceBetResponse {
  message: string;
  new_balance: number;
  bet_id: number;
}

export interface H2HTeam {
  id: number;
  name: string;
  image: string | null;
  wins: number;
  avg_score: number;
}

export interface RecentGame {
  game_date: string;
  home_team: string;
  home_score: number;
  visitor_team: string;
  visitor_score: number;
}

export interface H2HData {
  home_team: H2HTeam;
  visitor_team: H2HTeam;
  games_played: number;
  recent_games: RecentGame[];
}

export interface LineupPlayer {
  name: string;
  position: string | null;
  status: "confirmed" | "out" | "questionable" | "doubtful" | "probable";
  is_starter: boolean;
  image_url?: string | null;
  play_percentage?: number;
  is_expected_lineup?: boolean;
  player_id?: number;
  db_name?: string;
}

export interface LineupsData {
  away_team: string;
  home_team: string;
  away_players: LineupPlayer[];
  home_players: LineupPlayer[];
}

export interface LineupsResponse {
  game_id: number;
  away_team: string;
  home_team: string;
  game_date: string | null;
  lineups: LineupsData;
}

export interface TeamSummary {
  id: number;
  name: string;
  conference: string;
  wins: number;
  losses: number;
  conf_rank: number;
  image: string; // <-- adicionar campo da imagem
}

export interface RosterPlayer {
  id: number;
  name: string;
  position: string;
  image: string;
  age: number;
  height_cm: number;
  weight_kg: number;
}

export interface TeamDetails {
  id: number;
  name: string;
  conference: string;
  wins: number;
  losses: number;
  conf_rank: number;
  image: string; // imagem da equipa
  roster: RosterPlayer[];
  next_game?: {
    id: number;
    date: string;
    home_team: string;
    visitor_team: string;
    home_team_image: string;
    visitor_team_image: string;
    is_home: boolean;
  };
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
