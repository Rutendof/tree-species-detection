import { useEffect, useRef, useState } from "react";
import { getRange } from "./api.js";

/** Range map for the focused species. Cached per species; a stale response is ignored. */
export default function useRange(species) {
  const cache = useRef({});
  const [state, setState] = useState({ range: null, status: "idle" });
  useEffect(() => {
    if (!species) { setState({ range: null, status: "idle" }); return undefined; }
    if (cache.current[species]) { setState({ range: cache.current[species], status: "ready" }); return undefined; }
    let stale = false;
    setState({ range: null, status: "loading" });
    getRange(species)
      .then((r) => { cache.current[species] = r; if (!stale) setState({ range: r, status: "ready" }); })
      .catch(() => { if (!stale) setState({ range: null, status: "error" }); });
    return () => { stale = true; };
  }, [species]);
  return state;
}
