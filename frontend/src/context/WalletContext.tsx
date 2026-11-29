import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useBetSlip, type BetSlipItem } from "./BetSlipContext";
import { ApiError } from "../api/client";
import { balanceKey, useBalance, useMe, usePlaceBet } from "../api/session";

interface WalletContextValue {
    balance: number;
    loading: boolean;
    refreshBalance: () => Promise<void>;
    placeBet: (wager: number, items: BetSlipItem[]) => Promise<boolean>;
}

const WalletContext = createContext<WalletContextValue | null>(null);

export function WalletProvider({ children }: { children: ReactNode }) {
    const { data: me } = useMe();
    const { data: balance = 0, isLoading: loading, refetch } = useBalance(!!me);
    const placeBetMutation = usePlaceBet();
    const { clearSlip } = useBetSlip();
    const qc = useQueryClient();

    // A Sweat Station avisa quando há apostas avaliadas → atualizar saldo
    useEffect(() => {
        const onGraded = () => qc.invalidateQueries({ queryKey: balanceKey });
        window.addEventListener("bets-graded", onGraded);
        return () => window.removeEventListener("bets-graded", onGraded);
    }, [qc]);

    const refreshBalance = async () => { await refetch(); };

    const placeBet = async (wager: number, items: BetSlipItem[]) => {
        try {
            await placeBetMutation.mutateAsync({
                wager,
                items: items.map(item => ({
                    player_id: item.player_id,
                    player_name: item.player_name,
                    stat_key: item.market_key, // market_key → stat_key
                    stat_label: item.stat_label,
                    line: item.line,
                    selection: item.selection,
                    odds: item.odds,
                    game_date: item.game_date,
                    opponent_team_id: item.opponent_team_id,
                    opponent_team_name: item.opponent_team,
                    game_id: item.game_id,
                })),
            });
            clearSlip();
            return true;
        } catch (error) {
            if (error instanceof ApiError) {
                alert(`Erro ao colocar aposta: ${error.detail}`);
            } else {
                console.error("Error placing bet:", error);
                alert("Erro de conexão ao colocar aposta.");
            }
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
