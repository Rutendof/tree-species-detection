import { allTrees } from "./trees.js";

const TABS = ["identify", "plant", "guide", "saved"];
const DEFAULT = { tab: "identify", focus: null, period: "now", at: null };

/** Parse a location hash such as #tab=plant&tree=Adansonia%20digitata&at=29.5,-18.4 . Anything
 *  unrecognised falls back to the default, so a hand-edited link can never break the app. */
export function parseHash(hash) {
  const p = new URLSearchParams(String(hash).replace(/^#/, ""));
  const tab = TABS.includes(p.get("tab")) ? p.get("tab") : DEFAULT.tab;
  const tree = p.get("tree");
  const focus = allTrees().some((t) => t.name === tree) ? tree : null;
  const period = p.get("period") === "2050" ? "2050" : "now";
  const [lon, lat] = (p.get("at") || "").split(",").map(Number);
  const ok = Number.isFinite(lon) && Number.isFinite(lat) && Math.abs(lon) <= 180 && Math.abs(lat) <= 90;
  return { tab, focus, period, at: ok ? [lon, lat] : null };
}

export function buildHash({ tab, focus, period, at }) {
  const p = new URLSearchParams();
  if (tab !== DEFAULT.tab) p.set("tab", tab);
  if (focus) p.set("tree", focus);
  if (period !== "now") p.set("period", period);
  if (at) p.set("at", `${at[0].toFixed(3)},${at[1].toFixed(3)}`);
  const s = p.toString();
  return s ? `#${s}` : "";
}
