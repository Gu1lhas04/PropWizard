import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { FiDownload, FiShare2, FiX } from "react-icons/fi";
import { renderBetImage, shareOrDownload, type ShareBet } from "../lib/shareBetImage";

/**
 * Botão "Partilhar": gera a imagem e mostra-a numa pré-visualização. A partilha
 * em si fica num segundo toque, porque o menu de partilha do telemóvel (Safari)
 * só abre a partir de um toque direto, não depois de esperar pela imagem.
 */
export function ShareBetButton({ bet, label = "Partilhar", className = "" }: { bet: ShareBet; label?: string; className?: string }) {
  const [blob, setBlob] = useState<Blob | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canShareFiles = typeof navigator !== "undefined" && !!navigator.canShare;

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const open = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setBusy(true);
    try {
      const b = await renderBetImage(bet);
      setBlob(b);
      setPreview(URL.createObjectURL(b));
    } finally {
      setBusy(false);
    }
  };
  const close = () => { setBlob(null); setPreview(null); };

  return (
    <>
      <button
        onClick={open}
        disabled={busy}
        className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-md cursor-pointer disabled:opacity-60 ${className}`}
        style={{ backgroundColor: "var(--pw-accent-subtle)", color: "var(--pw-accent)" }}
      >
        <FiShare2 className="w-3.5 h-3.5" />
        {busy ? "A gerar..." : label}
      </button>
      {preview && blob && createPortal(
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/70" onClick={close}>
          <div
            className="relative flex flex-col items-center gap-4 max-h-full"
            onClick={(e) => e.stopPropagation()}
          >
            <button onClick={close} className="absolute -top-2 -right-2 p-2 rounded-full bg-black/60 text-white" aria-label="Fechar">
              <FiX />
            </button>
            <img src={preview} alt="Imagem da aposta" className="rounded-2xl shadow-2xl max-h-[75vh] w-auto" />
            <div className="flex gap-3">
              {canShareFiles && (
                <button
                  onClick={() => shareOrDownload(blob, "aposta-propwizard.png")}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg font-semibold"
                  style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
                >
                  <FiShare2 /> Partilhar
                </button>
              )}
              <a
                href={preview}
                download="aposta-propwizard.png"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg font-semibold border"
                style={{ borderColor: "var(--pw-accent)", color: canShareFiles ? "var(--pw-accent)" : "#fff", backgroundColor: canShareFiles ? "transparent" : "var(--pw-accent)" }}
              >
                <FiDownload /> Descarregar
              </a>
            </div>
          </div>
        </div>,
        document.body,
      )}
    </>
  );
}
