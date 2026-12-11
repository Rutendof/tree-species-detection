import Ring from "./Ring.jsx";
import TreePhoto from "./TreePhoto.jsx";
import { treeInfo } from "./trees.js";

const LABEL = {
  safe: "Safe bet",
  declining: "Declining by 2050",
  emerging: "Emerging by 2050",
  unsuitable: "Poor fit",
};

function Bar({ value, tone }) {
  return (
    <div className="bar" role="img" aria-label={`${Math.round(value * 100)} percent`}>
      <span className={`bar__fill bar__fill--${tone}`} style={{ width: `${Math.round(value * 100)}%` }} />
    </div>
  );
}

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
          <div className="cards">
            {best.map((s) => (
              <button key={s.name} type="button" className="card" onClick={() => onOpen(s.name)}>
                <TreePhoto name={s.name} className="card__img" />
                <span className="card__shade" />
                <span className="card__ring"><Ring value={s.in_2050} size={46} tone="future" label={`${treeInfo(s.name).common} fit in 2050`} caption="" /></span>
                <span className="card__name">{treeInfo(s.name).common}</span>
                <span className="card__score">{Math.round(s.in_2050 * 100)}% fit in 2050</span>
              </button>
            ))}
          </div>
        </>
      )}
      <h3 className="h3">Every species here</h3>
      <ul className="rows rows--photo">
        {data.species.map((s) => (
          <li key={s.name}>
            <button type="button" className="row row--btn" onClick={() => onOpen(s.name)}>
              <TreePhoto name={s.name} className="row__thumb" />
              <span className="row__main">
                <span className="row__head">
                  <span><strong>{treeInfo(s.name).common}</strong> <em className="sci">{s.name}</em></span>
                  <span>
                    {s.reliability === "low" && <span className="badge badge--unsuitable" title="Weaker map for this species">Low confidence</span>}{" "}
                    <span className={`badge badge--${s.verdict}`}>{LABEL[s.verdict]}</span>
                  </span>
                </span>
                <span className="row__bars">
                  <span className="muted">Now</span><Bar value={s.now} tone="now" />
                  <span className="muted">2050</span><Bar value={s.in_2050} tone="future" />
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
      <p className="note">{data.note}</p>
    </div>
  );
}
