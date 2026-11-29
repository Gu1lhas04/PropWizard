import { API_URL } from "../lib/api";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useBetSlip } from "./BetSlipContext";

interface WalletContextValue {
    balance: number;
    loading: boolean;
    refreshBalance: () => Promise<void>;
    placeBet: (wager: number, items: any[]) => Promise<boolean>;
}

const WalletContext = createContext<WalletContextValue | null>(null);

export function WalletProvider({ children }: { children: ReactNode }) {
    const [balance, setBalance] = useState<number>(0);
    const [loading, setLoading] = useState(true);
    const { clearSlip } = useBetSlip();

    const refreshBalance = async () => {
        try {
            const res = await fetch(`${API_URL}/wallet/balance`, { credentials: "include" });
            if (res.ok) {
                const data = await res.json();
                setBalance(data.balance);
            }
        } catch (error) {
            console.error("Error fetching balance:", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        refreshBalance();
        const interval = setInterval(refreshBalance, 60_000);
        const onGraded = () => refreshBalance();
        window.addEventListener("bets-graded", onGraded);
        return () => {
            clearInterval(interval);
            window.removeEventListener("bets-graded", onGraded);
        };
    }, []);

    const placeBet = async (wager: number, items: any[]) => {
        try {
            const payload = {
                wager,
                items: items.map(item => ({
                    player_id: item.player_id,
                    player_name: item.player_name,
                    stat_key: item.market_key, // Mapping market_key to stat_key
                    stat_label: item.stat_label,
                    line: item.line,
                    selection: item.selection,
                    odds: item.odds,
                    game_date: item.game_date,
                    opponent_team_id: item.opponent_team_id,
                    opponent_team_name: item.opponent_team,
                    game_id: item.game_id
                }))
            };

            const res = await fetch(`${API_URL}/bets/place`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                const data = await res.json();
                setBalance(data.new_balance); // Update balance immediately
                clearSlip(); // Clear the bet slip on success
                return true;
            } else {
                const err = await res.json().catch(() => ({}));
                // 422 (validação) devolve uma lista de erros; 400 devolve uma string
                const detail = Array.isArray(err.detail)
                    ? err.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join("\n")
                    : err.detail;
                alert(`Erro ao colocar aposta: ${detail || res.statusText}`);
                return false;
            }
        } catch (error) {
            console.error("Error placing bet:", error);
            alert("Erro de conexão ao colocar aposta.");
            return false;
        }
    };

    return (
        <WalletContext.Provider value={{ balance, loading, refreshBalance, placeBet }}>
            {children}
        </WalletContext.Provider>
    );
}

export function useWallet() {
    const ctx = useContext(WalletContext);
    if (!ctx) throw new Error("useWallet must be used within WalletProvider");
    return ctx;
}
