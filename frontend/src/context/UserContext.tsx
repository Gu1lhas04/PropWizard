import { API_URL } from "../lib/api";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

interface User {
  id: number;
  email: string;
  subscription_tier: "free" | "premium";
  subscription_expires_at: string | null;
}

interface UserContextValue {
  user: User | null;
  loading: boolean;
  isPremium: boolean;
  refresh: () => Promise<void>;
}

const UserContext = createContext<UserContextValue | null>(null);

export function UserProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    try {
      const res = await fetch(`${API_URL}/api/auth/me`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setUser(data);
      } else {
        setUser(null);
      }
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { refresh(); }, []);

  return (
    <UserContext.Provider value={{ user, loading, isPremium: user?.subscription_tier === "premium", refresh }}>
      {children}
    </UserContext.Provider>
  );
}

export function useUser() {
  const ctx = useContext(UserContext);
  if (!ctx) throw new Error("useUser must be used within UserProvider");
  return ctx;
}
