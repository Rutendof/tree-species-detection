import Shift from "./Shift.jsx";
import TreePhoto from "./TreePhoto.jsx";
import { treeInfo } from "./trees.js";

const LABEL = {
  safe: "Safe bet",
  declining: "Declining by 2050",
  emerging: "Emerging by 2050",
  unsuitable: "Poor fit",
};

export default function Outlook({ data, error, loading, onOpen = () => {} }) {
  if (loading) return <p className="muted">Reading the climate here...</p>;
  if (error) {
    return (
      <p className="error" role="alert">
        {error.code === "outside_coverage"
          ? "That spot is outside Southern Africa, or in water. Pick a point on land inside the region."
          : error.message}
      </p>
    );
  }
  if (!data) return <p className="muted">Click anywhere on the map to see which trees suit that place, now and in 2050.</p>;
  const best = data.species
    .filter((s) => s.in_2050 >= 0.5 && s.verdict !== "declining")
    .sort((a, b) => b.in_2050 - a.in_2050)
    .slice(0, 4);
  return (
    <div>
      {best.length > 0 && (
        <>
          <h3 className="h3">Best to plant here for 2050</h3>
          <div className="plates">
            {best.map((s, k) => (
              <button key={s.name} type="button" className="plate" onClick={() => onOpen(s.name)}>
                <TreePhoto name={s.name} className="plate__img" />
                <span className="plate__no">{String(k + 1).padStart(2, "0")}</span>
                <span className="plate__name">{treeInfo(s.name).common}</span>
                <span className="plate__sci">{s.name}</span>
                <Shift now={s.now} later={s.in_2050} label={treeInfo(s.name).common} />
              </button>
            ))}
          </div>
        </>
      )}
      <h3 className="h3">Every species here</h3>
      <ul className="list">
        {data.species.map((s) => (
          <li key={s.name}>
            <button type="button" className="entry" onClick={() => onOpen(s.name)}>
              <TreePhoto name={s.name} className="entry__thumb" />
              <span className="entry__main">
                <span className="entry__head">
                  <span><strong>{treeInfo(s.name).common}</strong> <em className="sci">{s.name}</em></span>
                  <span className={`verdict verdict--${s.verdict}`}>{LABEL[s.verdict]}</span>
                </span>
                <Shift now={s.now} later={s.in_2050} label={treeInfo(s.name).common} />
                {s.reliability === "low" && <span className="lowconf" title="Weaker map for this species">Low confidence</span>}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <p className="note">{data.note}</p>
    </div>
  );
}
