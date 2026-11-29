import { useEffect, useState } from "react";

/** Devolve `value` só depois de `delayMs` sem mudanças (comparação por JSON). */
export function useDebouncedValue<T>(value: T, delayMs: number): T {
  const serialized = JSON.stringify(value);
  const [debounced, setDebounced] = useState(serialized);

  useEffect(() => {
    const id = setTimeout(() => setDebounced(serialized), delayMs);
    return () => clearTimeout(id);
  }, [serialized, delayMs]);

  return JSON.parse(debounced) as T;
}
