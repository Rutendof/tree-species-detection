import TreePhoto from "./TreePhoto.jsx";
import { treeInfo } from "./trees.js";

/** The user's own list: trees they want to plant, and trees they have identified. */
export default function Saved({ favourites, journal, onOpen, onRemoveJournal, onClear }) {
  const empty = !favourites.length && !journal.length;
  return (
    <div>
      {empty && (
        <p className="empty">
          Nothing saved yet. Tap <strong>Save</strong> on a tree to build a planting list, or save an identified photo to your journal.
        </p>
      )}
      {favourites.length > 0 && (
        <>
          <h3 className="h3">My planting list</h3>
          <div className="plates">
            {favourites.map((n) => (
              <button key={n} type="button" className="plate" onClick={() => onOpen(n)}>
                <TreePhoto name={n} className="plate__img" />
                <span className="plate__name">{treeInfo(n).common}</span>
                <span className="plate__sci">{n}</span>
              </button>
            ))}
          </div>
        </>
      )}
      {journal.length > 0 && (
        <>
          <h3 className="h3">Journal</h3>
          <ul className="list">
            {journal.map((j) => (
              <li key={j.id} className="journal">
                <button type="button" className="entry" onClick={() => onOpen(j.name)}>
                  {j.thumb ? <img className="entry__thumb tphoto" src={j.thumb} alt="Your photo" /> : <TreePhoto name={j.name} className="entry__thumb" />}
                  <span className="entry__main">
                    <strong>{treeInfo(j.name).common}</strong> <em className="sci">{j.name}</em>
                    <span className="muted"> {Math.round(j.confidence * 100)}% sure · {new Date(j.date).toLocaleDateString()}
                      {j.at ? ` · ${j.at[1].toFixed(2)}°, ${j.at[0].toFixed(2)}°` : ""}</span>
                  </span>
                </button>
                <button type="button" className="x" aria-label={`Remove ${treeInfo(j.name).common} from journal`}
                        onClick={() => onRemoveJournal(j.id)}>×</button>
              </li>
            ))}
          </ul>
        </>
      )}
      {!empty && <button type="button" className="link link--danger" onClick={onClear}>Clear everything saved on this device</button>}
      <p className="note">Saved only on this device, in your browser. Nothing is uploaded.</p>
    </div>
  );
}
