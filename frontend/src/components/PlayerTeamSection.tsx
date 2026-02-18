// PlayerTeamSection.tsx
import React from "react";
import { useNavigate } from "react-router-dom";

interface TeamProps {
  team: string;
  team_image: string;
  position: string;
  team_id: number; // ← agora opcional
}



const PlayerTeamSection: React.FC<TeamProps> = ({ team, team_image, position, team_id }) => {
  const navigate = useNavigate();

  const handleTeamClick = (e: React.MouseEvent) => {
    e.stopPropagation(); // impede de disparar o onClick do PlayerListItem

    if (team_id) {
      navigate(`/teams/${team_id}`);
    }
  };

  return (
    <div
      onClick={handleTeamClick}
      className="flex items-center gap-2 mt-2 p-2 rounded-lg w-full cursor-pointer transition"
      style={{ backgroundColor: "var(--pw-surface-alt)" }}
    >
      <div className="w-10 h-10 rounded-full overflow-hidden flex items-center justify-center" style={{ backgroundColor: "var(--pw-border)", border: "1px solid var(--pw-border)" }}>
        {team_image ? (
          <img src={team_image} alt={team} className="object-cover w-full h-full" />
        ) : (
          <span className="text-sm font-bold" style={{ color: "var(--pw-text-muted)" }}>?</span>
        )}
      </div>

      <div className="flex flex-col">
        <span className="font-medium" style={{ color: "var(--pw-text-secondary)" }}>{team || "Equipa desconhecida"}</span>
        <span className="text-sm" style={{ color: "var(--pw-text-muted)" }}>{position || "Posição desconhecida"}</span>
      </div>
    </div>
    
  );
};

export default PlayerTeamSection;
