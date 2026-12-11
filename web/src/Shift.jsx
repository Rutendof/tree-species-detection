/** Fit today and in 2050 on one 0-100 scale: a dot for each, joined by a line that shows which
 *  way the climate is pushing the tree. The dashed tick marks the 50% "suitable" line. */
export default function Shift({ now, later, label = "" }) {
  const up = later >= now;
  const colour = up ? "var(--leaf)" : "var(--clay)";
  const pct = (v) => `${Math.min(Math.max(v, 0), 1) * 100}%`;
  const n = Math.round(now * 100), l = Math.round(later * 100);
  return (
    <span className="shift" role="img" aria-label={`${label} fit today ${n} percent, in 2050 ${l} percent`.trim()}>
      <span className="shift__track" aria-hidden="true">
        <i className="shift__tick" />
        <i className="shift__line" style={{ left: pct(Math.min(now, later)), width: `${Math.abs(later - now) * 100}%`, background: colour }} />
        <i className="shift__dot shift__dot--now" style={{ left: pct(now) }} />
        <i className="shift__dot shift__dot--later" style={{ left: pct(later), borderColor: colour }} />
      </span>
      <span className="shift__nums"><b>{n}</b> today <i>→</i> <b style={{ color: colour }}>{l}</b> in 2050</span>
    </span>
  );
}
