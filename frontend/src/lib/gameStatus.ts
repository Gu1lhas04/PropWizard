/** Texto do estado de um jogo: "Final", a hora de início na hora local, ou o estado ao vivo. */
export function formatGameStatus(game: { status: string; game_date: string }): string {
  if (game.status.toLowerCase().includes("final")) return "Final";
  if (game.status.startsWith("SCHEDULED:")) {
    const dateObj = new Date(game.status.replace("SCHEDULED:", ""));
    if (!isNaN(dateObj.getTime())) {
      return dateObj.toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit", hour12: false });
    }
  }
  if (game.status.includes("ET") || game.status.includes("PM") || game.status.includes("AM")) {
    // A BD guarda a hora de início em UTC: usar diretamente. Só jogos antigos guardados
    // à meia-noite precisam de converter o texto "7:30 pm ET".
    const tipoff = new Date(game.game_date);
    if (!isNaN(tipoff.getTime()) && (tipoff.getUTCHours() !== 0 || tipoff.getUTCMinutes() !== 0)) {
      return tipoff.toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit", hour12: false });
    }
    const dateObj = new Date(`${game.game_date.split("T")[0]} ${game.status.replace(" ET", "")} EST`);
    if (!isNaN(dateObj.getTime())) {
      return dateObj.toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit", hour12: false });
    }
  }
  return game.status;
}

/** "Los Angeles Lakers" → "Lakers"; "Portland Trail Blazers" → "Trail Blazers". */
export function teamNickname(name: string): string {
  if (/trail blazers$/i.test(name)) return "Trail Blazers";
  return name.split(" ").pop() ?? name;
}
