// PlayerListItem.tsx
import React from "react";
import PlayerTeamSection from "./PlayerTeamSection";

interface PlayerListItemProps {
  id: number;
  name: string;
  imageUrl: string;
  position: string;
  onClick: () => void;

  // equipa (opcional)
  team?: string;
  team_id?: number; 
  team_image?: string;
}

const PlayerListItem: React.FC<PlayerListItemProps> = ({
  team_id,
  name,
  imageUrl,
  position,
  team,
  team_image,
  onClick,
}) => {
   const showTeamSection = team && team_image && team_id !== undefined;

  return (
    <div
      onClick={onClick}
      className="flex flex-col items-center p-4 rounded-xl shadow hover:shadow-lg cursor-pointer transition-all duration-200"
      style={{ backgroundColor: "var(--pw-surface)", color: "var(--pw-text)" }}
    >
      {/* Imagem */}
      <div className="w-24 h-24 rounded-full overflow-hidden mb-3 border-4" style={{ backgroundColor: "var(--pw-surface-alt)", borderColor: "var(--pw-border)" }}>
        {imageUrl ? (
          <img src={imageUrl} alt={name} className="object-cover w-full h-full" />
        ) : (
          <span className="text-gray-400 text-2xl font-bold">{name.charAt(0)}</span>
        )}
      </div>

      {/* Nome */}
      <span className="font-semibold text-lg text-center" style={{ color: "var(--pw-text)" }}>{name}</span>

      {/* Posição */}
      <span className="text-sm mt-1" style={{ color: "var(--pw-text-muted)" }}>{position}</span>

      {/* Secção da equipa (opcional) */}
      {showTeamSection && (
        <PlayerTeamSection
          team={team!}
          team_image={team_image!}
          position={position}
          team_id={team_id} // ← agora aceita undefined sem erro
        />
      )}
    </div>
  );
};

export default PlayerListItem;
