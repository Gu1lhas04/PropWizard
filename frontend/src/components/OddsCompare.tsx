import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { BookOffer } from "../api/types";
import { BookLogo } from "./BookLogo";

/** Melhor odd de cada lado na linha principal (só se comparam odds na mesma linha). */
function bestAtLine(offers: BookOffer[], line: number) {
  const atLine = offers.filter((o) => o.line === line);
  const max = (side: "over_odds" | "under_odds") =>
    Math.max(...atLine.map((o) => o[side] ?? 0), 0) || null;
  return { over: max("over_odds"), under: max("under_odds") };
}

/** Tabela casa a casa: linha, over e under, com a melhor odd de cada lado destacada. */
export function OddsCompareTable({ offers, line }: { offers: BookOffer[]; line: number }) {
  const best = bestAtLine(offers, line);
  const cell = (o: BookOffer, side: "over_odds" | "under_odds") => {
    const value = o[side];
    const isBest = value != null && o.line === line && value === best[side === "over_odds" ? "over" : "under"];
    return (
      <td
        className={`px-2 py-1 text-center tabular-nums ${isBest ? "font-bold rounded" : ""}`}
        style={isBest ? { backgroundColor: "var(--pw-green-soft)", color: "var(--pw-green-text)" } : undefined}
      >
        {value != null ? value.toFixed(2) : "-"}
      </td>
    );
  };
  return (
    <table className="w-full text-xs">
      <thead>
        <tr style={{ color: "var(--pw-text-muted)" }}>
          <th className="px-2 py-1 text-left font-medium">Casa</th>
          <th className="px-2 py-1 text-center font-medium">Linha</th>
          <th className="px-2 py-1 text-center font-medium">Over</th>
          <th className="px-2 py-1 text-center font-medium">Under</th>
        </tr>
      </thead>
      <tbody style={{ color: "var(--pw-text)" }}>
        {offers.map((o) => (
          <tr key={o.bookmaker}>
            <td className="px-2 py-1">
              <span className="inline-flex items-center gap-1.5 font-semibold">
                <BookLogo name={o.bookmaker} size={18} />
                <span className="sr-only">{o.bookmaker}</span>
              </span>
            </td>
            <td
              className="px-2 py-1 text-center tabular-nums"
              style={o.line !== line ? { color: "var(--pw-text-muted)" } : undefined}
              title={o.line !== line ? "Esta casa não tem a linha principal; é a mais próxima" : undefined}
            >
              {o.line}
            </td>
            {cell(o, "over_odds")}
            {cell(o, "under_odds")}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Botão "N casas" que abre a comparação por cima da tabela de props. */
export function OddsCompareButton({ offers, line }: { offers?: BookOffer[] | null; line: number }) {
  // Posição no ecrã: a tabela de props tem scroll horizontal e cortaria um
  // painel posicionado dentro dela, por isso o painel vai para o <body>.
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!pos) return;
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node;
      if (!panelRef.current?.contains(t) && !buttonRef.current?.contains(t)) setPos(null);
    };
    const close = () => setPos(null);
    document.addEventListener("mousedown", onDown);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
    };
  }, [pos]);

  const toggle = () => {
    if (pos) return setPos(null);
    const r = buttonRef.current?.getBoundingClientRect();
    if (!r) return;
    const width = 260;
    const left = Math.min(Math.max(8, r.left + r.width / 2 - width / 2), window.innerWidth - width - 8);
    setPos({ top: r.bottom + 4, left });
  };

  if (!offers || offers.length === 0) return null;
  return (
    <div className="inline-block" onClick={(e) => e.stopPropagation()}>
      <button
        ref={buttonRef}
        onClick={toggle}
        className="text-[11px] font-medium px-1.5 py-0.5 rounded cursor-pointer whitespace-nowrap"
        style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" }}
      >
        {offers.length} {offers.length === 1 ? "casa" : "casas"} ▾
      </button>
      {pos && createPortal(
        <div
          ref={panelRef}
          className="fixed z-50 w-[260px] rounded-lg border shadow-lg p-2"
          style={{ top: pos.top, left: pos.left, backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
          onClick={(e) => e.stopPropagation()}
        >
          <OddsCompareTable offers={offers} line={line} />
        </div>,
        document.body,
      )}
    </div>
  );
}
