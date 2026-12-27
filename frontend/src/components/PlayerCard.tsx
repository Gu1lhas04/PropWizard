import { FaBirthdayCake, FaRulerVertical, FaWeight, FaBasketballBall } from "react-icons/fa";

export interface Player {
  id: number;
  name: string;
  image: string;
  team_name?: string;
  team_image?: string;
  age?: number;
  height_cm?: number;
  weight_kg?: number;
  position?: string;
}

interface PlayerCardProps {
  player: Player;
}

export default function PlayerCard({ player }: PlayerCardProps) {
  return (
    <div className="flex flex-row gap-3 md:gap-4 shadow-lg rounded-xl p-3 md:p-4 items-center md:items-start max-w-3xl" style={{ backgroundColor: "var(--pw-surface)", color: "var(--pw-text)" }}>
      {/* Imagem do jogador */}
      <div className="w-14 h-14 md:w-36 md:h-36 rounded-full overflow-hidden border-2 md:border-4 shrink-0" style={{ borderColor: "var(--pw-border)" }}>
        <img
          src={player.image}
          alt={player.name}
          className="w-full h-full object-cover hover:scale-105 transition-transform duration-300"
        />
      </div>

      {/* Informações */}
      <div className="flex-1 min-w-0 flex flex-col gap-0.5 md:gap-2">
        {/* Nome */}
        <h1 className="text-lg md:text-2xl font-bold truncate" style={{ color: "var(--pw-text)" }}>{player.name}</h1>

        {/* Equipa */}
        {player.team_name && (
          <div className="flex items-center gap-2">
            <img
              src={player.team_image}
              alt={player.team_name}
              className="w-6 h-6 md:w-8 md:h-8 object-contain"
            />
            <span className="font-medium text-sm md:text-base truncate" style={{ color: "var(--pw-text-secondary)" }}>{player.team_name}</span>
          </div>
        )}

        {/* Stats com badges e gradientes */}
        {/* telemóvel: tudo numa linha de texto (os 4 selos ocupavam meio ecrã) */}
        <p className="md:hidden text-xs truncate" style={{ color: "var(--pw-text-muted)" }}>
          {[player.position, player.age && `${player.age} anos`,
            player.height_cm && `${(player.height_cm / 100).toFixed(2).replace(".", ",")} m`,
            player.weight_kg && `${player.weight_kg} kg`].filter(Boolean).join(" · ")}
        </p>
        <div className="hidden md:flex flex-wrap gap-2 mt-3">
          {player.position && (
            <span className="flex items-center gap-1 px-2 py-1 rounded-full bg-linear-to-r from-blue-400 to-blue-600 text-white font-semibold text-xs">
              <FaBasketballBall className="w-3 h-3" /> {player.position}
            </span>
          )}
          {player.age && (
            <span className="flex items-center gap-1 px-2 py-1 rounded-full bg-linear-to-r from-green-400 to-green-600 text-white font-semibold text-xs">
              <FaBirthdayCake className="w-3 h-3" /> {player.age} anos
            </span>
          )}
          {player.height_cm && (
            <span className="flex items-center gap-1 px-2 py-1 rounded-full bg-linear-to-r from-purple-400 to-purple-600 text-white font-semibold text-xs">
              <FaRulerVertical className="w-3 h-3" /> {player.height_cm} cm
            </span>
          )}
          {player.weight_kg && (
            <span className="flex items-center gap-1 px-2 py-1 rounded-full bg-linear-to-r from-yellow-400 to-yellow-600 text-white font-semibold text-xs">
              <FaWeight className="w-3 h-3" /> {player.weight_kg} kg
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
