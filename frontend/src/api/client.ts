import { API_URL } from "../lib/api";
import type { components } from "./schema";

/** Tipos gerados a partir do OpenAPI do backend (npm run gen:api). */
export type Schemas = components["schemas"];

/** Erro HTTP com a mensagem "detail" do FastAPI já em texto. */
export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

type Query = Record<string, string | number | boolean | null | undefined | Array<string | number>>;

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  query?: Query;
  signal?: AbortSignal;
}

function buildUrl(path: string, query?: Query): string {
  const url = new URL(API_URL + path);
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value === undefined || value === null || value === "") continue;
    if (Array.isArray(value)) value.forEach((v) => url.searchParams.append(key, String(v)));
    else url.searchParams.set(key, String(value));
  }
  return url.toString();
}

/** O FastAPI devolve detail como string (400/404) ou lista de erros (422). */
function detailText(payload: unknown, fallback: string): string {
  const detail = (payload as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => (d as { msg?: string }).msg?.replace(/^Value error, /, ""))
      .filter(Boolean)
      .join("\n") || fallback;
  }
  return fallback;
}

/** Pedido ao backend: envia sempre o cookie de sessão e lança ApiError se falhar. */
export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, query, signal } = options;
  const res = await fetch(buildUrl(path, query), {
    method,
    credentials: "include",
    signal,
    headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  const payload = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, detailText(payload, res.statusText || `Erro ${res.status}`));
  return payload as T;
}
