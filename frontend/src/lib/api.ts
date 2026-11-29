// URL base da API do backend.
// Define VITE_API_URL no .env do frontend (ex: VITE_API_URL=https://api.propwizard.com).
export const API_URL: string = (
  import.meta.env.VITE_API_URL || "http://localhost:8082"
).replace(/\/+$/, "");
