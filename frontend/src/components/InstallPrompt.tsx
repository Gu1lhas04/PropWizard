import { useState, useSyncExternalStore } from "react";
import { FiDownload, FiShare, FiX } from "react-icons/fi";
import { canPromptInstall, isIosSafari, isStandalone, promptInstall, subscribeInstall } from "../lib/pwa";

const DISMISS_KEY = "pw-install-dismissed";

function wasDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISS_KEY) === "1";
  } catch {
    return false;
  }
}

/**
 * Aviso "Instalar a app" no telemóvel. Android/Chrome: botão que abre o pedido
 * de instalação. iPhone (Safari): explica o "Partilhar → Adicionar ao ecrã
 * principal", porque o Safari não deixa instalar por botão.
 */
export default function InstallPrompt() {
  const installable = useSyncExternalStore(subscribeInstall, canPromptInstall);
  const [dismissed, setDismissed] = useState(wasDismissed);

  const ios = isIosSafari();
  if (dismissed || isStandalone() || (!installable && !ios)) return null;

  const dismiss = () => {
    setDismissed(true);
    try {
      localStorage.setItem(DISMISS_KEY, "1");
    } catch {
      /* sem armazenamento: o aviso volta na próxima visita */
    }
  };

  return (
    <div
      className="md:hidden fixed left-1/2 -translate-x-1/2 bottom-24 z-40 w-[92%] max-w-md rounded-2xl border shadow-xl px-4 py-3 flex items-center gap-3"
      style={{ backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" }}
    >
      <img src="/icons/icon-192.png" alt="" className="w-10 h-10 rounded-xl shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold" style={{ color: "var(--pw-text)" }}>Instalar o PropWizard</p>
        {ios ? (
          <p className="text-xs" style={{ color: "var(--pw-text-secondary)" }}>
            Toca em <FiShare className="inline -mt-0.5" /> Partilhar e depois em “Adicionar ao ecrã principal”.
          </p>
        ) : (
          <p className="text-xs" style={{ color: "var(--pw-text-secondary)" }}>Abre como uma app, em ecrã inteiro.</p>
        )}
      </div>
      {!ios && (
        <button
          onClick={async () => { if (await promptInstall()) dismiss(); }}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-semibold shrink-0"
          style={{ backgroundColor: "var(--pw-accent)", color: "#fff" }}
        >
          <FiDownload /> Instalar
        </button>
      )}
      <button onClick={dismiss} aria-label="Fechar" className="p-1 shrink-0" style={{ color: "var(--pw-text-muted)" }}>
        <FiX />
      </button>
    </div>
  );
}
