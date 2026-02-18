import { createContext, useContext, useReducer, useEffect, useState, type ReactNode } from "react";

export interface BetSlipItem {
  id: string;
  player_id: number;
  player_name: string;
  player_image: string | null;
  stat_label: string;
  market_key: string;
  line: number;
  selection: "over" | "under";
  odds: number;
  opponent_team: string | null;
  opponent_team_id: number | null;
  opponent_image: string | null;
  game_date: string | null;
  is_home: boolean | null;
  game_id: string | null;
}

interface BetSlipState {
  items: BetSlipItem[];
  isOpen: boolean;
}

type BetSlipAction =
  | { type: "ADD_ITEM"; payload: BetSlipItem }
  | { type: "REMOVE_ITEM"; payload: string }
  | { type: "CLEAR" }
  | { type: "TOGGLE_OPEN" }
  | { type: "SET_OPEN"; payload: boolean }
  | { type: "HYDRATE"; payload: BetSlipItem[] };

interface BetSlipContextValue {
  items: BetSlipItem[];
  isOpen: boolean;
  addItem: (item: BetSlipItem) => void;
  removeItem: (id: string) => void;
  clearSlip: () => void;
  isInSlip: (id: string) => boolean;
  toggleSlip: () => void;
  setOpen: (open: boolean) => void;
  totalOdds: number;
}

const STORAGE_KEY = "propwizard_betslip";

function reducer(state: BetSlipState, action: BetSlipAction): BetSlipState {
  switch (action.type) {
    case "ADD_ITEM": {
      if (state.items.some((i) => i.id === action.payload.id)) return state;
      return { ...state, items: [...state.items, action.payload] };
    }
    case "REMOVE_ITEM":
      return { ...state, items: state.items.filter((i) => i.id !== action.payload) };
    case "CLEAR":
      return { ...state, items: [] };
    case "TOGGLE_OPEN":
      return { ...state, isOpen: !state.isOpen };
    case "SET_OPEN":
      return { ...state, isOpen: action.payload };
    case "HYDRATE":
      return { ...state, items: action.payload };
    default:
      return state;
  }
}

const BetSlipContext = createContext<BetSlipContextValue | null>(null);

export function BetSlipProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, { items: [], isOpen: false });
  const [hydrated, setHydrated] = useState(false);

  // Hydrate from localStorage on mount
  useEffect(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored) as BetSlipItem[];
        if (Array.isArray(parsed)) {
          dispatch({ type: "HYDRATE", payload: parsed });
        }
      }
    } catch {
      // ignore invalid data
    }
    setHydrated(true);
  }, []);

  // Persist to localStorage on change
  useEffect(() => {
    if (hydrated) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.items));
    }
  }, [state.items, hydrated]);

  const totalOdds = state.items.reduce((acc, item) => acc * item.odds, 1);

  const value: BetSlipContextValue = {
    items: state.items,
    isOpen: state.isOpen,
    addItem: (item) => dispatch({ type: "ADD_ITEM", payload: item }),
    removeItem: (id) => dispatch({ type: "REMOVE_ITEM", payload: id }),
    clearSlip: () => dispatch({ type: "CLEAR" }),
    isInSlip: (id) => state.items.some((i) => i.id === id),
    toggleSlip: () => dispatch({ type: "TOGGLE_OPEN" }),
    setOpen: (open) => dispatch({ type: "SET_OPEN", payload: open }),
    totalOdds,
  };

  return <BetSlipContext.Provider value={value}>{children}</BetSlipContext.Provider>;
}

export function useBetSlip(): BetSlipContextValue {
  const ctx = useContext(BetSlipContext);
  if (!ctx) throw new Error("useBetSlip must be used within BetSlipProvider");
  return ctx;
}
