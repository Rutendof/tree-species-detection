import { useState } from "react";
import TreePhoto from "./TreePhoto.jsx";
import { allTrees } from "./trees.js";

export const matches = (t, q) => `${t.common} ${t.name}`.toLowerCase().includes(q.trim().toLowerCase());

/** Browse every tree the app knows, as a searchable photo grid. When a map point is pinned,
 *  "Suits my pin" narrows the grid to the trees that are still suitable there in 2050. */
export default function Guide({ onOpen, outlook }) {
  const [q, setQ] = useState("");
  const [onlyHere, setOnlyHere] = useState(false);
  const fits = new Set(outlook?.species.filter((s) => s.in_2050 >= 0.5).map((s) => s.name));
  const list = allTrees().filter((t) => matches(t, q) && (!onlyHere || fits.has(t.name)));
  return (
    <div>
      <input className="search" type="search" placeholder="Search by name, e.g. baobab" value={q}
             onChange={(e) => setQ(e.target.value)} aria-label="Search trees" />
      {outlook && (
        <label className="check">
          <input type="checkbox" checked={onlyHere} onChange={(e) => setOnlyHere(e.target.checked)} /> Only trees that suit my pin in 2050
        </label>
      )}
      <div className="grid">
        {list.map((t) => (
          <button key={t.name} type="button" className="tile" onClick={() => onOpen(t.name)}>
            <TreePhoto name={t.name} className="tile__img" />
            <span className="tile__name">{t.common}</span>
          </button>
        ))}
      </div>
      {!list.length && <p className="empty">No tree matches that.</p>}
    </div>
  );
}
