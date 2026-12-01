import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FiBell, FiCheck, FiLock, FiSend } from "react-icons/fi";
import { ApiError } from "../api/client";
import {
  useTelegramLink, useTelegramPrefs, useTelegramStatus, useTelegramTest, useTelegramUnlink,
} from "../api/telegram";
import type { TelegramPrefs } from "../api/types";

const ALERTS: { key: keyof TelegramPrefs; title: string; text: string; premium?: boolean }[] = [
  { key: "bets", title: "Apostas corrigidas", text: "Quando uma aposta tua é ganha, perdida ou anulada." },
  {
    key: "lineups", title: "Cinco inicial confirmado",
    text: "Quando uma equipa confirma os titulares do jogo (com os 5 nomes). Cerca de duas mensagens por jogo.",
  },
  {
    key: "prop_injuries", premium: true, title: "Ausências com props",
    text: "Quando um jogador com props hoje passa a OUT — as linhas dos colegas podem ainda não ter mexido.",
  },
];

function Toggle({ on, disabled, onChange }: { on: boolean; disabled?: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      role="switch"
      aria-checked={on}
      disabled={disabled}
      onClick={() => onChange(!on)}
      className="relative w-11 h-6 rounded-full transition-colors shrink-0 disabled:opacity-50"
      style={{ backgroundColor: on ? "var(--pw-accent)" : "var(--pw-border)" }}
    >
      <span
        className="absolute top-0.5 w-5 h-5 rounded-full bg-white transition-all"
        style={{ left: on ? "1.375rem" : "0.125rem" }}
      />
    </button>
  );
}

export default function AlertsPage() {
  const navigate = useNavigate();
  const [waiting, setWaiting] = useState(false);
  // à espera de que o utilizador carregue em "Começar" no Telegram: ver o estado a cada 3s
  const { data: status, isLoading } = useTelegramStatus({ refetchInterval: waiting ? 3000 : false });
  const link = useTelegramLink();
  const unlink = useTelegramUnlink();
  const prefs = useTelegramPrefs();
  const test = useTelegramTest();

  if (waiting && status?.linked) setWaiting(false);

  const connect = () => {
    // abrir a janela já no clique (depois de esperar pela API o browser bloquearia)
    const win = window.open("", "_blank");
    link.mutate(undefined, {
      onSuccess: ({ url }) => {
        if (win) win.location.href = url;
        else window.location.href = url;
        setWaiting(true);
      },
      onError: () => win?.close(),
    });
  };

  const card = "rounded-xl border p-6";
  const cardStyle = { backgroundColor: "var(--pw-surface)", borderColor: "var(--pw-border)" };

  return (
    <div className="p-6 max-w-3xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2 flex items-center gap-3" style={{ color: "var(--pw-text)" }}>
          <FiBell /> Alertas
        </h1>
        <p style={{ color: "var(--pw-text-secondary)" }}>Recebe avisos no Telegram, mesmo com a app fechada.</p>
      </div>

      {isLoading || !status ? (
        <div className={card} style={cardStyle}>
          <div className="h-6 w-40 rounded animate-pulse" style={{ backgroundColor: "var(--pw-surface-alt)" }} />
        </div>
      ) : !status.available ? (
        <div className={card} style={cardStyle}>
          <p style={{ color: "var(--pw-text-secondary)" }}>Os alertas no Telegram ainda não estão disponíveis.</p>
        </div>
      ) : (
        <>
          <div className={`${card} mb-6`} style={cardStyle}>
            <div className="flex flex-col sm:flex-row sm:items-center gap-4 justify-between">
              <div className="flex items-center gap-3">
                <span className="rounded-full p-3" style={{ backgroundColor: "#229ED91f", color: "#229ED9" }}>
                  <FiSend size={22} />
                </span>
                <div>
                  <p className="font-semibold" style={{ color: "var(--pw-text)" }}>Telegram</p>
                  <p className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>
                    {status.linked
                      ? <>Ligado a <b>@{status.bot_username}</b></>
                      : waiting
                        ? "No Telegram, carrega em Começar (Start)… à espera"
                        : "Liga a tua conta ao bot do PropWizard"}
                  </p>
                </div>
              </div>
              {status.linked ? (
                <div className="flex gap-2">
                  <button
                    onClick={() => test.mutate()}
                    disabled={test.isPending}
                    className="px-4 py-2 rounded-lg text-sm font-semibold border"
                    style={{ borderColor: "var(--pw-border)", color: "var(--pw-text)" }}
                  >
                    {test.isSuccess ? <span className="inline-flex items-center gap-1"><FiCheck /> Enviada</span> : "Enviar teste"}
                  </button>
                  <button
                    onClick={() => unlink.mutate()}
                    className="px-4 py-2 rounded-lg text-sm font-semibold"
                    style={{ backgroundColor: "var(--pw-red-soft)", color: "var(--pw-red-text)" }}
                  >
                    Desligar
                  </button>
                </div>
              ) : (
                <button
                  onClick={connect}
                  disabled={link.isPending}
                  className="px-5 py-2.5 rounded-lg font-semibold"
                  style={{ backgroundColor: "#229ED9", color: "#fff" }}
                >
                  {waiting ? "Abrir outra vez" : "Ligar ao Telegram"}
                </button>
              )}
            </div>
            {test.isError && (
              <p className="text-sm mt-3" style={{ color: "var(--pw-red-text)" }}>
                {test.error instanceof ApiError ? test.error.message : "Não foi possível enviar a mensagem de teste."}
              </p>
            )}
          </div>

          <div className={card} style={cardStyle}>
            <p className="font-semibold mb-4" style={{ color: "var(--pw-text)" }}>Que alertas queres receber?</p>
            <div className="space-y-5">
              {ALERTS.map((a) => {
                const locked = a.premium && !status.premium;
                return (
                  <div key={a.key} className="flex items-start gap-4 justify-between">
                    <div>
                      <p className="font-medium flex items-center gap-2" style={{ color: "var(--pw-text)" }}>
                        {a.title}
                        {a.premium && (
                          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded"
                                style={{ backgroundColor: "var(--pw-accent-subtle)", color: "var(--pw-accent)" }}>
                            PREMIUM
                          </span>
                        )}
                      </p>
                      <p className="text-sm" style={{ color: "var(--pw-text-secondary)" }}>{a.text}</p>
                      {locked && (
                        <button onClick={() => navigate("/premium")} className="text-xs mt-1 inline-flex items-center gap-1"
                                style={{ color: "var(--pw-accent)" }}>
                          <FiLock /> Disponível com Premium
                        </button>
                      )}
                    </div>
                    <Toggle
                      on={!locked && status.prefs[a.key]}
                      disabled={locked || prefs.isPending}
                      onChange={(v) => prefs.mutate({ ...status.prefs, [a.key]: v })}
                    />
                  </div>
                );
              })}
            </div>
            {!status.linked && (
              <p className="text-xs mt-5" style={{ color: "var(--pw-text-muted)" }}>
                Os alertas só são enviados depois de ligares a conta ao Telegram.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
