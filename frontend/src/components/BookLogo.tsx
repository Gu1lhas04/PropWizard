import { useState } from "react";

/**
 * Logótipo de uma casa de apostas. Ordem:
 *   1. /bookmakers/<slug>.png (frontend/public/bookmakers/) — põe lá o logótipo oficial;
 *   2. o ícone do site da casa (serviço de favicons da Google);
 *   3. o nome, em texto.
 */
const BOOKMAKERS: Record<string, { slug: string; domain?: string }> = {
  Leon: { slug: "leon", domain: "leon.bet" },
  "22Bet": { slug: "22bet", domain: "22bet.com" },
  LSbet: { slug: "lsbet", domain: "lsbet.com" },
  BetOnBlack: { slug: "betonblack", domain: "betonblack.io" },
  Bet7: { slug: "bet7" },
};

function sources(name: string): string[] {
  const info = BOOKMAKERS[name];
  if (!info) return [];
  const list = [`/bookmakers/${info.slug}.png`];
  if (info.domain) list.push(`https://www.google.com/s2/favicons?domain=${info.domain}&sz=64`);
  return list;
}

export function BookLogo({ name, size = 16, className = "" }: { name: string; size?: number; className?: string }) {
  const [attempt, setAttempt] = useState(0);
  const src = sources(name)[attempt];

  if (!src) {
    return <span className={`text-[10px] font-semibold ${className}`}>{name}</span>;
  }
  return (
    <img
      src={src}
      alt={name}
      title={name}
      width={size}
      height={size}
      className={`inline-block rounded-sm object-contain align-middle ${className}`}
      style={{ width: size, height: size }}
      onError={() => setAttempt((a) => a + 1)}
    />
  );
}
