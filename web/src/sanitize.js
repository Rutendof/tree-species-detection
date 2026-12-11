import { allTrees } from "./trees.js";

const KNOWN = new Set(allTrees().map((t) => t.name));
const THUMB = /^data:image\/jpeg;base64,[A-Za-z0-9+/=]{1,60000}$/;

/** Anything read back from localStorage could have been edited (by the user, an extension, or
 *  script injected elsewhere on the same origin), so it is re-validated before it is rendered. */
export function cleanJournal(raw) {
  if (!Array.isArray(raw)) return [];
  return raw.flatMap((e) => {
    if (!e || typeof e !== "object" || !KNOWN.has(e.name)) return [];
    const c = Number(e.confidence);
    const at = Array.isArray(e.at) && e.at.length === 2 && Math.abs(e.at[0]) <= 180 && Math.abs(e.at[1]) <= 90 ? [Number(e.at[0]), Number(e.at[1])] : null;
    const date = typeof e.date === "string" && !Number.isNaN(Date.parse(e.date)) ? e.date : new Date(0).toISOString();
    return [{ id: Number.isFinite(e.id) ? e.id : Date.now(), name: e.name, confidence: Number.isFinite(c) ? Math.min(Math.max(c, 0), 1) : 0,
      thumb: typeof e.thumb === "string" && THUMB.test(e.thumb) ? e.thumb : null, date, at }];
  }).slice(0, 30);
}

export function cleanFavourites(raw) {
  return Array.isArray(raw) ? [...new Set(raw.filter((n) => KNOWN.has(n)))] : [];
}
