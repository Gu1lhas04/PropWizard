// hooks/useSearch.ts
import { useState } from "react";

export function useSearch() {
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const search = async (query: string) => {
    if (!query) return;
    setLoading(true);
    try {
      const [playersRes, teamsRes] = await Promise.all([
        fetch(`/api/search/players?query=${query}`),
        fetch(`/api/search/teams?query=${query}`)
      ]);
      const players = await playersRes.json();
      const teams = await teamsRes.json();
      setResults([...players, ...teams]);
    } catch (err) {
      console.error("Erro na pesquisa:", err);
    } finally {
      setLoading(false);
    }
  };

  return { results, loading, search };
}
