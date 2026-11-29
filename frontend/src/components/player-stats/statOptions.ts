import type { GameLog } from "../../api/types";

export interface StatOption {
  key: keyof GameLog;
  label: string;
  color: string;
  market_key?: string;
}

export const STAT_OPTIONS: StatOption[] = [
  { key: "pts", label: "PTS", color: "#3b82f6", market_key: "player_points" },
  { key: "ast", label: "AST", color: "#10b981", market_key: "player_assists" },
  { key: "reb", label: "REB", color: "#f59e0b", market_key: "player_rebounds" },
  { key: "fg3m", label: "3PM", color: "#8b5cf6", market_key: "player_threes" },
  { key: "stl", label: "STL", color: "#ef4444", market_key: "player_steals" },
  { key: "blk", label: "BLK", color: "#6366f1", market_key: "player_blocks" },
  { key: "pts_ast", label: "PTS+AST", color: "#ec4899", market_key: "player_points_assists" },
  { key: "pts_reb", label: "PTS+REB", color: "#14b8a6", market_key: "player_points_rebounds" },
  { key: "ast_reb", label: "REB+AST", color: "#f97316", market_key: "player_rebounds_assists" },
  { key: "pts_ast_reb", label: "PTS+AST+REB", color: "#a855f7", market_key: "player_points_rebounds_assists" },
];

// NBA Team logos mapping
export const TEAM_LOGOS: Record<string, string> = {
  "ATL": "https://cdn.nba.com/logos/nba/1610612737/global/L/logo.svg",
  "BOS": "https://cdn.nba.com/logos/nba/1610612738/global/L/logo.svg",
  "BKN": "https://cdn.nba.com/logos/nba/1610612751/global/L/logo.svg",
  "CHA": "https://cdn.nba.com/logos/nba/1610612766/global/L/logo.svg",
  "CHI": "https://cdn.nba.com/logos/nba/1610612741/global/L/logo.svg",
  "CLE": "https://cdn.nba.com/logos/nba/1610612739/global/L/logo.svg",
  "DAL": "https://cdn.nba.com/logos/nba/1610612742/global/L/logo.svg",
  "DEN": "https://cdn.nba.com/logos/nba/1610612743/global/L/logo.svg",
  "DET": "https://cdn.nba.com/logos/nba/1610612765/global/L/logo.svg",
  "GSW": "https://cdn.nba.com/logos/nba/1610612744/global/L/logo.svg",
  "HOU": "https://cdn.nba.com/logos/nba/1610612745/global/L/logo.svg",
  "IND": "https://cdn.nba.com/logos/nba/1610612754/global/L/logo.svg",
  "LAC": "https://cdn.nba.com/logos/nba/1610612746/global/L/logo.svg",
  "LAL": "https://cdn.nba.com/logos/nba/1610612747/global/L/logo.svg",
  "MEM": "https://cdn.nba.com/logos/nba/1610612763/global/L/logo.svg",
  "MIA": "https://cdn.nba.com/logos/nba/1610612748/global/L/logo.svg",
  "MIL": "https://cdn.nba.com/logos/nba/1610612749/global/L/logo.svg",
  "MIN": "https://cdn.nba.com/logos/nba/1610612750/global/L/logo.svg",
  "NOP": "https://cdn.nba.com/logos/nba/1610612740/global/L/logo.svg",
  "NYK": "https://cdn.nba.com/logos/nba/1610612752/global/L/logo.svg",
  "OKC": "https://cdn.nba.com/logos/nba/1610612760/global/L/logo.svg",
  "ORL": "https://cdn.nba.com/logos/nba/1610612753/global/L/logo.svg",
  "PHI": "https://cdn.nba.com/logos/nba/1610612755/global/L/logo.svg",
  "PHX": "https://cdn.nba.com/logos/nba/1610612756/global/L/logo.svg",
  "POR": "https://cdn.nba.com/logos/nba/1610612757/global/L/logo.svg",
  "SAC": "https://cdn.nba.com/logos/nba/1610612758/global/L/logo.svg",
  "SAS": "https://cdn.nba.com/logos/nba/1610612759/global/L/logo.svg",
  "TOR": "https://cdn.nba.com/logos/nba/1610612761/global/L/logo.svg",
  "UTA": "https://cdn.nba.com/logos/nba/1610612762/global/L/logo.svg",
  "WAS": "https://cdn.nba.com/logos/nba/1610612764/global/L/logo.svg",
};
