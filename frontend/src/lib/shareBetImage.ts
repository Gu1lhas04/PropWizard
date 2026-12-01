/**
 * Imagem de uma aposta para partilhar (stories: 1080×1920).
 *
 * Desenhada à mão num <canvas>, sem bibliotecas: assim controlamos o aspeto e
 * uma foto de jogador que não deixe ser usada no canvas (CORS) só passa a
 * iniciais em vez de estragar a imagem toda. Mostra só as odds, nunca valores,
 * e não tem rodapé.
 */
import logoUrl from "../assets/logo.png";

export interface ShareSelection {
  player_name: string;
  player_image?: string | null;
  stat: string;              // "PTS", "REB"...
  line: number;
  selection: "OVER" | "UNDER";
  odds: number;
  result?: string | null;    // WON / LOST / VOID (apostas já corrigidas)
  opponent?: string | null;  // equipa adversária
  is_home?: boolean | null;  // true → "vs", false → "@"
  game_time?: string | null; // ISO com hora, ou só a data (YYYY-MM-DD)
}

export interface ShareBet {
  selections: ShareSelection[];
  total_odds: number;
  status: "PENDING" | "WON" | "LOST" | "CANCELLED";
}

const W = 1080;
const H = 1920;
const PAD = 80;
const MAX_ROWS = 4; // mais do que isto não cabe em 1920px (o resto vai em "+ N seleções")

const C = {
  bgTop: "#0d1020",
  bgBottom: "#1b1f3a",
  card: "rgba(255,255,255,0.06)",
  border: "rgba(255,255,255,0.12)",
  text: "#f3f4f8",
  muted: "#9aa0b8",
  accent: "#7aa2f7",
  green: "#4fd1a5",
  red: "#f7768e",
  yellow: "#e0af68",
};

const STATUS = {
  PENDING: { label: "PENDENTE", color: C.yellow },
  WON: { label: "GANHA ✓", color: C.green },
  LOST: { label: "PERDIDA ✗", color: C.red },
  CANCELLED: { label: "CANCELADA", color: C.muted },
} as const;

function loadImage(src: string, crossOrigin = true): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image();
    if (crossOrigin) img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function fitText(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string {
  if (ctx.measureText(text).width <= maxWidth) return text;
  let t = text;
  while (t.length > 1 && ctx.measureText(t + "…").width > maxWidth) t = t.slice(0, -1);
  return t + "…";
}

const WEEKDAYS = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"];
const pad2 = (n: number) => String(n).padStart(2, "0");

/** "vs Boston Celtics · ter 02/12 · 01:30" (hora local de quem partilha). */
export function gameLine(s: ShareSelection): string {
  const parts: string[] = [];
  if (s.opponent && s.opponent !== "N/A") parts.push(`${s.is_home === false ? "@" : "vs"} ${s.opponent}`);
  if (s.game_time) {
    const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(s.game_time);
    const d = new Date(dateOnly ? `${s.game_time}T12:00:00` : s.game_time);
    if (!isNaN(d.getTime())) {
      const day = `${WEEKDAYS[d.getDay()]} ${pad2(d.getDate())}/${pad2(d.getMonth() + 1)}`;
      parts.push(dateOnly ? day : `${day} · ${pad2(d.getHours())}:${pad2(d.getMinutes())}`);
    }
  }
  return parts.join(" · ");
}

function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
}

/** Desenha a foto (ou as iniciais) num círculo. */
function drawAvatar(ctx: CanvasRenderingContext2D, img: HTMLImageElement | null, name: string, cx: number, cy: number, r: number) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(122,162,247,0.18)";
  ctx.fill();
  ctx.clip();
  if (img) {
    // fotos da NBA são 1040×760: recortar o centro-topo para o rosto
    const side = Math.min(img.width, img.height);
    const sx = (img.width - side) / 2;
    ctx.drawImage(img, sx, 0, side, side, cx - r, cy - r, r * 2, r * 2);
  } else {
    ctx.fillStyle = C.accent;
    ctx.font = `700 ${Math.round(r * 0.8)}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(initials(name), cx, cy + 2);
  }
  ctx.restore();
}

export async function renderBetImage(bet: ShareBet): Promise<Blob> {
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d")!;
  await document.fonts?.ready;

  const rows = bet.selections.slice(0, MAX_ROWS);
  const [logo, ...photos] = await Promise.all([
    loadImage(logoUrl, false),
    ...rows.map((s) => (s.player_image ? loadImage(s.player_image) : Promise.resolve(null))),
  ]);

  // Fundo
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, C.bgTop);
  bg.addColorStop(1, C.bgBottom);
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);
  const glow = ctx.createRadialGradient(W * 0.8, 200, 0, W * 0.8, 200, 700);
  glow.addColorStop(0, "rgba(122,162,247,0.25)");
  glow.addColorStop(1, "rgba(122,162,247,0)");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, W, H);

  // Cabeçalho: logótipo + nome
  let y = 150;
  if (logo) ctx.drawImage(logo, PAD, y - 60, 120, 120);
  ctx.fillStyle = C.text;
  ctx.font = "800 64px system-ui, sans-serif";
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.fillText("PropWizard", PAD + (logo ? 150 : 0), y);

  // Bloco do meio (tipo + seleções + odd total), centrado na vertical entre
  // o cabeçalho e o rodapé, para não ficar um vazio com poucas seleções.
  const rowH = 230;
  const gap = 28;
  const extraRow = bet.selections.length > rows.length ? 70 : 0;
  const blockH = 100 + rows.length * (rowH + gap) + extraRow + 40 + 260;
  const blockTop = Math.max(300, (H - blockH) / 2);

  // Tipo de aposta + estado
  y = blockTop + 40;
  ctx.fillStyle = C.muted;
  ctx.font = "600 40px system-ui, sans-serif";
  ctx.fillText(rows.length > 1 || bet.selections.length > 1 ? `MÚLTIPLA · ${bet.selections.length} SELEÇÕES` : "APOSTA SIMPLES", PAD, y);

  const st = STATUS[bet.status];
  ctx.font = "800 38px system-ui, sans-serif";
  const pillW = ctx.measureText(st.label).width + 64;
  roundRect(ctx, W - PAD - pillW, y - 40, pillW, 80, 40);
  ctx.fillStyle = st.color + "26";
  ctx.fill();
  ctx.strokeStyle = st.color;
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.fillStyle = st.color;
  ctx.textAlign = "center";
  ctx.fillText(st.label, W - PAD - pillW / 2, y + 2);

  // Seleções
  const listTop = blockTop + 100;
  rows.forEach((s, i) => {
    const top = listTop + i * (rowH + gap);
    roundRect(ctx, PAD, top, W - PAD * 2, rowH, 32);
    ctx.fillStyle = C.card;
    ctx.fill();
    ctx.strokeStyle = s.result === "WON" ? C.green : s.result === "LOST" ? C.red : C.border;
    ctx.lineWidth = s.result === "WON" || s.result === "LOST" ? 4 : 2;
    ctx.stroke();

    drawAvatar(ctx, photos[i] ?? null, s.player_name, PAD + 100, top + rowH / 2, 62);

    const textX = PAD + 195;
    const oddsW = 200;
    ctx.textAlign = "left";
    ctx.fillStyle = C.text;
    ctx.font = "700 46px system-ui, sans-serif";
    ctx.fillText(fitText(ctx, s.player_name, W - PAD * 2 - 195 - oddsW - 20), textX, top + 62);

    const pick = `${s.selection === "OVER" ? "Over" : "Under"} ${s.line} ${s.stat}`;
    ctx.font = "700 40px system-ui, sans-serif";
    ctx.fillStyle = s.selection === "OVER" ? C.green : C.red;
    ctx.fillText(pick, textX, top + 118);
    if (s.result === "WON" || s.result === "LOST" || s.result === "VOID") {
      const w = ctx.measureText(pick).width;
      ctx.font = "800 40px system-ui, sans-serif";
      ctx.fillStyle = s.result === "WON" ? C.green : s.result === "LOST" ? C.red : C.muted;
      ctx.fillText(s.result === "WON" ? "✓" : s.result === "LOST" ? "✗" : "anulada", textX + w + 20, top + 118);
    }

    const game = gameLine(s);
    if (game) {
      ctx.font = "500 32px system-ui, sans-serif";
      ctx.fillStyle = C.muted;
      // por baixo das odds: pode usar a largura toda do cartão
      ctx.fillText(fitText(ctx, game, W - PAD - 40 - textX), textX, top + 174);
    }

    ctx.textAlign = "right";
    ctx.fillStyle = C.text;
    ctx.font = "800 60px system-ui, sans-serif";
    ctx.fillText(s.odds.toFixed(2), W - PAD - 40, top + rowH / 2);
  });

  let afterList = listTop + rows.length * (rowH + gap);
  if (bet.selections.length > rows.length) {
    ctx.textAlign = "center";
    ctx.fillStyle = C.muted;
    ctx.font = "600 38px system-ui, sans-serif";
    ctx.fillText(`+ ${bet.selections.length - rows.length} seleções`, W / 2, afterList + 20);
    afterList += 70;
  }

  // Odd total
  const totalTop = afterList + 40 - gap;
  roundRect(ctx, PAD, totalTop, W - PAD * 2, 260, 40);
  const tg = ctx.createLinearGradient(PAD, totalTop, W - PAD, totalTop + 260);
  tg.addColorStop(0, "rgba(122,162,247,0.25)");
  tg.addColorStop(1, "rgba(187,154,247,0.18)");
  ctx.fillStyle = tg;
  ctx.fill();
  ctx.textAlign = "center";
  ctx.fillStyle = C.muted;
  ctx.font = "600 40px system-ui, sans-serif";
  ctx.fillText("ODD TOTAL", W / 2, totalTop + 75);
  ctx.fillStyle = C.text;
  ctx.font = "900 120px system-ui, sans-serif";
  ctx.fillText(bet.total_odds.toFixed(2), W / 2, totalTop + 175);


  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("canvas vazio"))), "image/png"),
  );
}

/** Partilha pelo menu do telemóvel; onde não existir, descarrega o PNG. */
export async function shareOrDownload(blob: Blob, filename: string): Promise<"shared" | "downloaded" | "cancelled"> {
  const file = new File([blob], filename, { type: "image/png" });
  if (navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file], title: "A minha aposta no PropWizard" });
      return "shared";
    } catch (e) {
      if ((e as DOMException).name === "AbortError") return "cancelled";
    }
  }
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return "downloaded";
}
