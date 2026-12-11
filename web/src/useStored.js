import { useCallback, useState } from "react";

/** useState that persists to localStorage. Corrupt or blocked storage falls back quietly to
 *  the initial value, because saving a favourite must never be able to break the app. */
export default function useStored(key, initial, clean = (v) => v) {
  const [value, setValue] = useState(() => {
    try {
      const raw = localStorage.getItem(key);
      return raw === null ? initial : clean(JSON.parse(raw));
    } catch { return initial; }
  });
  const set = useCallback((next) => {
    setValue((prev) => {
      const v = typeof next === "function" ? next(prev) : next;
      try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* storage full or blocked */ }
      return v;
    });
  }, [key]);
  return [value, set];
}
