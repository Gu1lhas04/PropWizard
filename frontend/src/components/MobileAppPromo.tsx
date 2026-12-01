import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import QRCode from "qrcode";
import { FiSmartphone, FiX } from "react-icons/fi";

const DISMISS_KEY = "pw-mobile-app-card-dismissed";

/** Janela com o código QR do site e os passos para instalar a app no telemóvel. */
export function MobileAppModal({ onClose }: { onClose: () => void }) {
  const [qr, setQr] = useState<string | null>(null);
  const url = `${window.location.origin}/dashboard`;

  useEffect(() => {
    QRCode.toDataURL(url, { width: 220, margin: 1, color: { dark: "#0f1117", light: "#ffffff" } })
      .then(setQr)
      .catch(() => setQr(null));
  }, [url]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/60" onClick={onClose}>
      <div
        className="relative w-full max-w-lg rounded-2xl border shadow-2xl p-6"
        style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)", color: "var(--pw-text)" }}
        onClick={(e) => e.stopPropagation()}
      >
        <button onClick={onClose} className="absolute top-4 right-4" aria-label="Fechar" style={{ color: "var(--pw-text-muted)" }}>
          <FiX />
        </button>
        <div className="flex items-center gap-3 mb-1">
          <img src="/icons/icon-192.png" alt="" className="w-10 h-10 rounded-xl" />
          <h2 className="text-xl font-bold">PropWizard no telemóvel</h2>
        </div>
        <p className="text-sm mb-5" style={{ color: "var(--pw-text-secondary)" }}>
          Instala a app no ecrã principal: abre em ecrã inteiro, como qualquer outra app, sem passar pela loja.
        </p>
        <div className="flex flex-col sm:flex-row gap-6 items-center sm:items-start">
          <div className="shrink-0 text-center">
            <div className="rounded-xl bg-white p-2 w-[156px] h-[156px] flex items-center justify-center">
              {qr ? <img src={qr} alt="Código QR do PropWizard" className="w-full h-full" /> : <FiSmartphone size={40} color="#0f1117" />}
            </div>
            <p className="text-xs mt-2" style={{ color: "var(--pw-text-muted)" }}>Aponta a câmara</p>
          </div>
          <div className="text-sm space-y-4">
            <div>
              <p className="font-semibold mb-1">iPhone (Safari)</p>
              <ol className="list-decimal list-inside space-y-0.5" style={{ color: "var(--pw-text-secondary)" }}>
                <li>Abre o site no Safari</li>
                <li>Toca em Partilhar</li>
                <li>"Adicionar ao ecrã principal"</li>
              </ol>
            </div>
            <div>
              <p className="font-semibold mb-1">Android (Chrome)</p>
              <ol className="list-decimal list-inside space-y-0.5" style={{ color: "var(--pw-text-secondary)" }}>
                <li>Abre o site no Chrome</li>
                <li>Toca em "Instalar" no aviso, ou no menu ⋮ → "Instalar app"</li>
              </ol>
            </div>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}

function wasDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISS_KEY) === "1";
  } catch {
    return false;
  }
}

/**
 * Cartão no canto do ecrã (só no computador) a avisar que há app para
 * telemóvel. Fechado uma vez, não volta; a entrada na barra lateral fica.
 */
export default function MobileAppPromo() {
  const [dismissed, setDismissed] = useState(wasDismissed);
  const [open, setOpen] = useState(false);

  const dismiss = () => {
    setDismissed(true);
    try {
      localStorage.setItem(DISMISS_KEY, "1");
    } catch {
      /* sem armazenamento: volta a aparecer na próxima visita */
    }
  };

  return (
    <>
      {!dismissed && (
        <div
          className="hidden md:flex fixed bottom-6 left-28 z-40 items-center gap-3 rounded-2xl border shadow-xl pl-3 pr-2 py-2.5 max-w-sm"
          style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
        >
          <span className="rounded-xl p-2" style={{ backgroundColor: "var(--pw-accent-subtle)", color: "var(--pw-accent)" }}>
            <FiSmartphone size={20} />
          </span>
          <button onClick={() => setOpen(true)} className="text-left cursor-pointer">
            <p className="text-sm font-semibold" style={{ color: "var(--pw-text)" }}>Também há app para telemóvel</p>
            <p className="text-xs" style={{ color: "var(--pw-accent)" }}>Ver como instalar →</p>
          </button>
          <button onClick={dismiss} aria-label="Fechar" className="p-1.5" style={{ color: "var(--pw-text-muted)" }}>
            <FiX />
          </button>
        </div>
      )}
      {open && <MobileAppModal onClose={() => setOpen(false)} />}
    </>
  );
}
