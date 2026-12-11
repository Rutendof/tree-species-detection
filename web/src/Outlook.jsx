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

export default function Outlook({ data, error, loading }) {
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
  return (
    <div>
      <ul className="rows">
        {data.species.map((s) => (
          <li key={s.name} className="row">
            <div className="row__head">
              <span className="row__name">{s.name}</span>
              <span>
                {s.reliability === "low" && <span className="badge badge--unsuitable" title="Weaker map for this species">Low confidence</span>}{" "}
                <span className={`badge badge--${s.verdict}`}>{LABEL[s.verdict]}</span>
              </span>
            </div>
            <div className="row__bars">
              <span className="muted">Now</span><Bar value={s.now} tone="now" />
              <span className="muted">2050</span><Bar value={s.in_2050} tone="future" />
            </div>
          </li>
        ))}
      </ul>
      <p className="note">{data.note}</p>
    </div>
  );
}
