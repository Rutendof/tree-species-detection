/** A small radial gauge: how suitable a place is, 0 to 1. */
export default function Ring({ value, size = 64, tone = "now", label, caption }) {
  const r = (size - 8) / 2, c = 2 * Math.PI * r, pct = Math.round(value * 100);
  return (
    <figure className={`ring ring--${tone}`} style={{ width: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${label}: ${pct} percent`}>
        <circle className="ring__track" cx={size / 2} cy={size / 2} r={r} />
        <circle className="ring__arc" cx={size / 2} cy={size / 2} r={r} strokeDasharray={`${c * value} ${c}`}
                transform={`rotate(-90 ${size / 2} ${size / 2})`} />
        <text x="50%" y="50%" dy=".35em" textAnchor="middle" className="ring__num">{pct}</text>
      </svg>
      <figcaption>{caption ?? label}</figcaption>
    </figure>
  );
}
