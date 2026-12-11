import { useCallback, useRef, useState } from "react";
import { getOutlook } from "./api.js";

const EMPTY = { data: null, error: null, loading: false, at: null };

/** Outlook for a clicked point. Only the latest click may update the state, so a slow
 *  response for an earlier click can never overwrite a newer one. */
export default function useOutlook() {
  const [state, setState] = useState(EMPTY);
  const latest = useRef(0);

  const pick = useCallback(async (lon, lat) => {
    const id = ++latest.current;
    setState({ ...EMPTY, loading: true, at: [lon, lat] });
    try {
      const data = await getOutlook(lon.toFixed(4), lat.toFixed(4));
      if (id === latest.current) setState({ ...EMPTY, data, at: [lon, lat] });
    } catch (error) {
      if (id === latest.current) setState({ ...EMPTY, error, at: [lon, lat] });
    }
  }, []);

  return { state, pick };
}
