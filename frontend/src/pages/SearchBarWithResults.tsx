import { useSearch } from "../api/queries";
import React, { useState, useEffect } from "react";
import { FiSearch } from "react-icons/fi";
import { useNavigate } from "react-router-dom";





const SearchBarWithResults: React.FC = () => {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  // Só pesquisar 300ms depois de parar de escrever
  const [debouncedQuery, setDebouncedQuery] = useState("");
  useEffect(() => {
    const timeoutId = setTimeout(() => setDebouncedQuery(query), 300);
    return () => clearTimeout(timeoutId);
  }, [query]);

  const { data, isFetching: loading } = useSearch(query ? debouncedQuery : "");
  const players = (query && data?.players) || [];
  const teams = (query && data?.teams) || [];
  const showResults = !!query && !!data;

  return (
    <div className="relative w-full max-w-3xl mx-auto">

      {/* SEARCH BAR */}
      <div
        className="flex items-center shadow-md rounded-full px-5 py-3 gap-3 transition-all"
        style={{
          backgroundColor: "var(--pw-input-bg)",
          border: "1px solid var(--pw-input-border)",
        }}
      >
        <FiSearch className="w-5 h-5 shrink-0" style={{ color: "var(--pw-text-muted)" }} />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Pesquisar jogadores ou equipas..."
          className="flex-1 min-w-0 bg-transparent focus:outline-none text-ellipsis"
          style={{ color: "var(--pw-text)" }}
        />
      </div>

      {/* RESULTS DROPDOWN */}
      {showResults && (
          <div
            className="absolute top-full left-0 right-0 mt-2 shadow-xl rounded-xl p-3 z-50 max-h-80 overflow-y-auto"
            style={{
              backgroundColor: "var(--pw-surface)",
              border: "1px solid var(--pw-border)",
            }}
          >

          {loading && (
            <div className="p-4 text-center" style={{ color: "var(--pw-text-muted)" }}>A carregar...</div>
          )}

          {/* PLAYERS */}
          {players.length > 0 && (
            <>
              <h3 className="px-2 py-2 text-sm font-semibold" style={{ color: "var(--pw-text-secondary)" }}>
                Jogadores
              </h3>

              {players.map((p) => (
                <div
                key={p.player_id}
                className="flex items-center gap-4 p-3 rounded-lg cursor-pointer transition"
                style={{ }}
                onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = "var(--pw-surface-alt)")}
                onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = "transparent")}
                onClick={() => {
                  navigate(`/player/${p.player_id}`);
                  setQuery("");
                }}
              >
                  <img
                    src={`https://cdn.nba.com/headshots/nba/latest/260x190/${p.player_id}.png`}
                    alt={p.name}
                    className="w-14 h-14 rounded-full object-cover"
                    style={{ imageRendering: "crisp-edges" }}
                  />
                  <div>
                    <div className="font-semibold" style={{ color: "var(--pw-text)" }}>{p.name}</div>
                    <div className="text-sm" style={{ color: "var(--pw-text-muted)" }}>
                      {p.team_name && `${p.team_name} • `}
                      {p.position && `${p.position} • `}
                      {p.age && `${p.age} anos`}
                    </div>
                  </div>
                </div>
              ))}
            </>
          )}

          {/* TEAMS */}
          {teams.length > 0 && (
            <>
              <h3 className="px-2 py-2 text-sm font-semibold mt-3" style={{ color: "var(--pw-text-secondary)" }}>
                Equipas
              </h3>

              {teams.map((t) => (
                <div
                key={t.team_id}
                className="flex items-center gap-4 p-3 rounded-lg cursor-pointer transition"
                onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = "var(--pw-surface-alt)")}
                onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = "transparent")}
                onClick={() => {
                  navigate(`/teams/${t.team_id}`);
                  setQuery("");
                }}
              >
                  <img
                    src={t.image}
                    alt={t.name}
                    className="w-14 h-14 object-contain rounded-lg"
                  />
                  <div className="font-semibold" style={{ color: "var(--pw-text)" }}>{t.name}</div>
                </div>
              ))}
            </>
          )}

          {players.length === 0 && teams.length === 0 && !loading && (
            <div className="p-4 text-center" style={{ color: "var(--pw-text-muted)" }}>Sem resultados</div>
          )}
        </div>
      )}
    </div>
  );
};

export default SearchBarWithResults;
