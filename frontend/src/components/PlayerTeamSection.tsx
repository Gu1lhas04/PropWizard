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
      className="flex items-center gap-2 mt-2 bg-gray-100 p-2 rounded-lg w-full cursor-pointer hover:bg-gray-200 transition"
    >
      <div className="w-10 h-10 rounded-full overflow-hidden bg-gray-300 flex items-center justify-center border border-gray-200">
        {team_image ? (
          <img src={team_image} alt={team} className="object-cover w-full h-full" />
        ) : (
          <span className="text-gray-500 text-sm font-bold">?</span>
        )}
      </div>

      <div className="flex flex-col">
        <span className="font-medium text-gray-700">{team || "Equipa desconhecida"}</span>
        <span className="text-gray-500 text-sm">{position || "Posição desconhecida"}</span>
      </div>
    </div>
    
  );
};

export default PlayerTeamSection;
