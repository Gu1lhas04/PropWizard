import { useState, type Dispatch, type SetStateAction } from "react";
import { useNavigate } from "react-router-dom";
import { FiLock } from "react-icons/fi";
import type { Teammate } from "../../api/types";

interface TeammateFiltersProps {
  teammates: Teammate[];
  isPremium: boolean;
  withoutTeammates: Teammate[];
  setWithoutTeammates: Dispatch<SetStateAction<Teammate[]>>;
  withTeammates: Teammate[];
  setWithTeammates: Dispatch<SetStateAction<Teammate[]>>;
}

/** Filtros "jogos SEM / COM colega" do gráfico (premium). */
export function TeammateFilters({
  teammates, isPremium, withoutTeammates, setWithoutTeammates, withTeammates, setWithTeammates,
}: TeammateFiltersProps) {
  const navigate = useNavigate();
  const [isWithoutDropdownOpen, setIsWithoutDropdownOpen] = useState(false);
  const [isWithDropdownOpen, setIsWithDropdownOpen] = useState(false);
  const selectedTeammates = withoutTeammates;

  const toggleTeammate = (teammate: Teammate) => {
    if (selectedTeammates.find(t => t.id === teammate.id)) {
      setWithoutTeammates(prev => prev.filter(t => t.id !== teammate.id));
    } else {
      setWithoutTeammates(prev => [...prev, teammate]);
    }
    setIsWithoutDropdownOpen(false);
  };

  // Teammate filters: SEM e COM
  return (
    <div className="flex items-center gap-2">
      {!isPremium ? (
        <button
          onClick={() => navigate("/premium")}
          className="px-3 py-1.5 md:py-2 border rounded-lg text-sm font-medium flex items-center gap-1.5 opacity-60 hover:opacity-100 transition-opacity"
          style={{ borderColor: "var(--pw-border)", color: "var(--pw-text-muted)" }}
        >
          <FiLock size={13} />
          Filtro colegas
        </button>
      ) : (
      <>
      {/* SEM colega */}
      <div className="relative">
        <button
          onClick={() => { setIsWithoutDropdownOpen(!isWithoutDropdownOpen); setIsWithDropdownOpen(false); }}
          className={`px-3 py-1.5 md:py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${withoutTeammates.length > 0 ? 'bg-red-50 border-red-200 text-red-700' : 'bg-white border-gray-200 text-gray-700 hover:bg-gray-50'}`}
        >
          {withoutTeammates.length > 0 ? `Sem (${withoutTeammates.length})` : 'Sem Colega'}
          <span className="text-xs">▼</span>
        </button>

        {isWithoutDropdownOpen && (
          <div className="absolute top-full mt-2 w-72 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-80 overflow-y-auto left-0">
            <div className="p-3 sticky top-0 bg-white border-b border-gray-100 mb-1 z-10">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Jogos SEM:</p>
            </div>
            {teammates.map(t => {
              const isSelected = selectedTeammates.some(st => st.id === t.id);

              // Status color
              let statusColor = "bg-gray-400"; // Default/Available
              let statusText = "";

              if (t.status === "out") {
                statusColor = "bg-red-500";
                statusText = "OUT";
              } else if (t.status === "questionable") {
                statusColor = "bg-orange-500";
                statusText = "GTD";
              } else if (t.status === "doubtful") {
                statusColor = "bg-orange-600";
                statusText = "DBT";
              } else if (t.status === "probable") {
                statusColor = "bg-yellow-500";
                statusText = "PROB";
              } else if (t.status === "confirmed" || t.is_starter) {
                statusColor = "bg-green-500";
              }

              return (
                <div
                  key={t.id}
                  onClick={() => toggleTeammate(t)}
                  className={`flex items-center gap-3 p-3 cursor-pointer hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0 ${isSelected ? 'bg-red-50' : ''}`}
                >
                  {/* Avatar */}
                  <div className="relative w-10 h-10 rounded-full bg-gray-200 overflow-hidden flex-shrink-0 border border-gray-100">
                    {t.image ? (
                      <img src={t.image} alt={t.name} className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-xs text-gray-500 font-bold">{t.name.substring(0, 2)}</div>
                    )}
                  </div>

                  {/* Info */}
                  <div className="flex-1">
                    <p className={`text-sm font-bold ${isSelected ? 'text-red-700' : 'text-gray-900'}`}>{t.name}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className={`w-2 h-2 rounded-full ${statusColor}`}></span>
                      <span className="text-xs text-gray-500 font-bold">{statusText || (t.status === 'confirmed' ? 'Available' : (t.status || 'Unknown'))}</span>
                    </div>                 </div>

                  {isSelected && <span className="text-red-500 font-bold text-lg">✓</span>}
                </div>
              );
            })}
            {teammates.length === 0 && (
              <div className="p-4 text-center text-sm text-gray-500">Sem dados de colegas.</div>
            )}
          </div>
        )}
      </div>

      {/* COM colega */}
      <div className="relative">
        <button
          onClick={() => { setIsWithDropdownOpen(!isWithDropdownOpen); setIsWithoutDropdownOpen(false); }}
          className={`px-3 py-1.5 md:py-2 border rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${withTeammates.length > 0 ? 'bg-green-50 border-green-200 text-green-700' : 'bg-white border-gray-200 text-gray-700 hover:bg-gray-50'}`}
        >
          {withTeammates.length > 0 ? `Com (${withTeammates.length})` : 'Com Colega'}
          <span className="text-xs">▼</span>
        </button>

        {isWithDropdownOpen && (
          <div className="absolute top-full mt-2 w-72 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-80 overflow-y-auto left-0">
            <div className="p-3 sticky top-0 bg-white border-b border-gray-100 mb-1 z-10">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Jogos COM:</p>
            </div>
            {teammates.map(t => {
              const isSelected = withTeammates.some(st => st.id === t.id);
              let statusColor = "bg-gray-400";
              if (t.status === "out") statusColor = "bg-red-500";
              else if (t.status === "questionable") statusColor = "bg-orange-500";
              else if (t.status === "confirmed" || t.is_starter) statusColor = "bg-green-500";
              return (
                <div
                  key={t.id}
                  onClick={() => {
                    setWithTeammates(prev =>
                      prev.find(x => x.id === t.id) ? prev.filter(x => x.id !== t.id) : [...prev, t]
                    );
                    setIsWithDropdownOpen(false);
                  }}
                  className={`flex items-center gap-3 p-3 cursor-pointer hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0 ${isSelected ? 'bg-green-50' : ''}`}
                >
                  <div className="relative w-10 h-10 rounded-full bg-gray-200 overflow-hidden flex-shrink-0 border border-gray-100">
                    {t.image
                      ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" />
                      : <div className="w-full h-full flex items-center justify-center text-xs text-gray-500 font-bold">{t.name.substring(0, 2)}</div>}
                  </div>
                  <div className="flex-1">
                    <p className={`text-sm font-bold ${isSelected ? 'text-green-700' : 'text-gray-900'}`}>{t.name}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className={`w-2 h-2 rounded-full ${statusColor}`}></span>
                      <span className="text-xs text-gray-500">{t.position || ""}</span>
                    </div>
                  </div>
                  {isSelected && <span className="text-green-500 font-bold text-lg">✓</span>}
                </div>
              );
            })}
            {teammates.length === 0 && (
              <div className="p-4 text-center text-sm text-gray-500">Sem dados de colegas.</div>
            )}
          </div>
        )}
      </div>

      {/* Avatar chips para "Sem" e "Com" */}
      <div className="flex items-center gap-1">
        {withoutTeammates.map(t => (
          <div key={`wo-${t.id}`} className="relative group w-9 h-9 rounded-full border-2 border-red-300 bg-gray-200 overflow-hidden shadow-sm">
            {t.image ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center text-[10px] font-bold text-gray-500">{t.name.substring(0, 2)}</div>}
            <button onClick={() => setWithoutTeammates(prev => prev.filter(x => x.id !== t.id))} className="absolute inset-0 flex items-center justify-center bg-red-500/80 text-white text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity rounded-full">✕</button>
          </div>
        ))}
        {withTeammates.map(t => (
          <div key={`w-${t.id}`} className="relative group w-9 h-9 rounded-full border-2 border-green-400 bg-gray-200 overflow-hidden shadow-sm">
            {t.image ? <img src={t.image} alt={t.name} className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center text-[10px] font-bold text-gray-500">{t.name.substring(0, 2)}</div>}
            <button onClick={() => setWithTeammates(prev => prev.filter(x => x.id !== t.id))} className="absolute inset-0 flex items-center justify-center bg-red-500/80 text-white text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity rounded-full">✕</button>
          </div>
        ))}
      </div>

      {/* Overlay to close dropdowns */}
      {(isWithoutDropdownOpen || isWithDropdownOpen) && (
        <div className="fixed inset-0 z-40" onClick={() => { setIsWithoutDropdownOpen(false); setIsWithDropdownOpen(false); }} />
      )}
      </>
      )}
    </div>
  );
}
