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

export interface PlayerListEntry {
  id: number;
  name: string;
  team: string;
  position: string;
  imageUrl: string;
  team_image: string;
  team_id: number;
}

export interface SearchPlayer {
  player_id: number;
  name: string;
  image: string;
  team_name?: string;
  position?: string;
  age?: number;
  height_cm?: number;
  weight_kg?: number;
}

export interface SearchTeam {
  team_id: number;
  name: string;
  image: string;
}

/** Jogo como vem de /live-scoreboard e de /games/ (os campos live só no placar). */
export interface ScheduleGame {
  id: number;
  nba_game_id: string;
  game_date: string;
  status: string;
  game_status_id?: number;
  live_period?: number;
  live_clock?: string;
  home_team: string;
  home_team_tricode?: string;
  home_team_image: string | null;
  home_score: number | null;
  visitor_team: string;
  visitor_team_tricode?: string;
  visitor_team_image: string | null;
  visitor_score: number | null;
}

export interface PropOutcome {
    bookmaker: string;
    label: string; // Over/Under
    point: number;
    price: number;
    last_updated: string;
    game_id?: string;
    opponent_team?: string;
    opponent_team_id?: number;
    game_date?: string;
}

export interface PlayerPropsData {
    player_name: string;
    team: string;
    props: Record<string, PropOutcome[]>;
}

/** Item de uma aposta como vem de /bets/history. */
export interface BetHistoryItem {
  player_id: number;
  player_name: string;
  player_image: string | null;
  team_abbr: string;
  team_image: string | null;
  opponent: string;
  opponent_image: string | null;
  matchup: string | null;
  stat_key: string;
  stat: string;
  line: number;
  selection: string;
  odds: number;
  result: string | null;
  game_date: string | null;
  game_id: string | null;
}

export interface BetHistoryEntry {
  id: number;
  status: string;
  wager: number;
  odds: number;
  payout: number;
  created_at: string;
  items: BetHistoryItem[];
}

/** Stats ao vivo de um jogador (/bets/live-stats), indexado por player_id. */
export interface LivePlayerStats {
  pts: number; reb: number; ast: number; stl: number; blk: number; fg3m: number;
  pts_ast: number; pts_reb: number; ast_reb: number; pts_ast_reb: number;
  minutes_played: number;
  game_id: string;
  game_status: number;
  period: number;
  clock: string;
  player_name: string;
  [key: string]: number | string;
}

export interface GameLog {
  game_id: string;
  game_date: string;
  matchup: string;
  wl: string;
  min: number | null;
  pts: number;
  ast: number;
  reb: number;
  stl: number;
  blk: number;
  tov: number;
  fg3m: number;
  fgm?: number | null;
  fga?: number | null;
  fg3a?: number | null;
  pts_ast: number;
  pts_reb: number;
  ast_reb: number;
  pts_ast_reb: number;
  opponent_team_abbr: string | null;
}

export interface PropLine {
  line: number;
  over_odds: number;
  under_odds: number;
}

export interface PlayerHistoryData {
  player_name: string;
  history: GameLog[];
  prop_lines?: Record<string, PropLine>;
  opponents?: string[];
  next_game?: NextGame | null;
  tracking_stats?: TrackingStats;
  fetching?: boolean;
}

export interface Teammate {
  id: number;
  name: string;
  image?: string | null;
  position?: string | null;
  status?: string;
  [key: string]: unknown;
}

export interface BoxscorePlayer {
    personId: number;
    name: string;
    jerseyNum: string;
    position: string;
    starter: boolean;
    oncourt: boolean;
    played: boolean;
    status: string;
    notPlayingReason: string;
    notPlayingDescription: string;
    minutes: string;
    points: number;
    rebounds: number;
    reboundsOffensive: number;
    reboundsDefensive: number;
    assists: number;
    steals: number;
    blocks: number;
    turnovers: number;
    fouls: number;
    fgM: number;
    fgA: number;
    fgPct: number;
    fg3M: number;
    fg3A: number;
    fg3Pct: number;
    ftM: number;
    ftA: number;
    ftPct: number;
}

export interface BoxscoreTeam {
    teamId: number;
    name: string;
    score: number;
    players: BoxscorePlayer[];
}

export interface GameBoxscore {
    game_id: number;
    nba_game_id: string;
    status: string;
    period: number;
    clock: string;
    home_team: BoxscoreTeam;
    away_team: BoxscoreTeam;
}

export interface Shot {
    personId: number;
    playerName: string;
    teamId: number;
    x: number;
    y: number;
    shotResult: string;
    actionType: string;
    subType: string;
    period: number;
    clock: string;
    description: string;
}

export interface PlayByPlayAction {
    actionNumber: number;
    period: number;
    clock: string;
    timeActual: string;
    teamId: number;
    teamTricode: string;
    personId: number;
    playerName: string;
    playerNameI: string;
    actionType: string;
    subType: string;
    descriptor: string;
    description: string;
    scoreHome: string;
    scoreAway: string;
    isFieldGoal?: boolean;
    shotResult?: string;
    pointsTotal?: number;
    assistPersonId?: number;
    assistPlayerNameInitial?: string;
    assistTotal?: number;
    isRebound?: boolean;
    reboundTotal?: number;
    reboundDefensiveTotal?: number;
    reboundOffensiveTotal?: number;
    isSteal?: boolean;
    stealPersonId?: number;
    isBlock?: boolean;
    blockPersonId?: number;
    isTurnover?: boolean;
    turnoverTotal?: number;
}

export interface NextGame {
  opponent_team: string | null;
  opponent_team_id: number | null;
  opponent_abbr: string | null;
  opponent_image: string | null;
  game_date: string | null;
  game_id: string;
  is_home: boolean;
}

export interface TrackingStats {
  potential_ast?: number;
  ast?: number;
  ast_conversion_rate?: number;
  reb_chances?: number;
  reb?: number;
  reb_conversion_rate?: number;
  adj_reb_chance_pct?: number;
}
