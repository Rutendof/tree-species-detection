import TreePhoto from "./TreePhoto.jsx";
import { allTrees } from "./trees.js";

/** Browse every tree the app knows, as a photo grid. */
export default function Guide({ onOpen }) {
  return (
    <div>
      <p className="muted">All 20 trees the app knows. Tap one to see its photos and where it can grow.</p>
      <div className="grid">
        {allTrees().map((t) => (
          <button key={t.name} type="button" className="tile" onClick={() => onOpen(t.name)}>
            <TreePhoto name={t.name} className="tile__img" />
            <span className="tile__name">{t.common}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
