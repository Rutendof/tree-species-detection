import { useState } from "react";
import TreePhoto from "./TreePhoto.jsx";
import { photoUrl, treeInfo } from "./trees.js";

const LABEL = { safe: "Safe bet", declining: "Declining by 2050", emerging: "Emerging by 2050", unsuitable: "Poor fit" };

/** One tree, field-guide style: photos with credit, what to look for, and (when a map point
 *  has been picked) how it fares there now and in 2050. */
export default function SpeciesView({ name, outlook, period, onPeriod, onBack, rangeState, saved = false, onToggleSave = () => {}, onShare = () => {} }) {
  const info = treeInfo(name);
  const [i, setI] = useState(0);
  const photo = info.photos[i];
  const here = outlook?.species.find((s) => s.name === name);
  return (
    <div className="species">
      <div className="species__bar">
        <button type="button" className="link" onClick={onBack}>← Back</button>
        <span>
          <button type="button" className={`pill${saved ? " is-on" : ""}`} aria-pressed={saved} onClick={() => onToggleSave(name)}>
            {saved ? "★ Saved" : "☆ Save"}
          </button>
          <button type="button" className="pill" onClick={onShare}>Share link</button>
        </span>
      </div>
      <div className="species__hero">
        <TreePhoto name={name} photo={photo} className="species__img" />
        {photo && (
          <p className="credit">
            Photo: {photo.creator} · <a href={photo.licenseUrl} target="_blank" rel="noreferrer">{photo.license}</a> ·{" "}
            <a href={photo.source} target="_blank" rel="noreferrer">iNaturalist</a>
          </p>
        )}
      </div>
      {info.photos.length > 1 && (
        <div className="thumbs" role="tablist" aria-label="Photos">
          {info.photos.map((p, k) => (
            <button key={p.file} type="button" role="tab" aria-selected={k === i}
                    className={`thumbs__btn${k === i ? " is-on" : ""}`} onClick={() => setI(k)}>
              <img src={photoUrl(p.file)} alt="" loading="lazy" />
            </button>
          ))}
        </div>
      )}
      <h2 className="species__name">{info.common}</h2>
      <p className="species__sci">{name}</p>
      {info.tip && <p className="tip"><strong>Look for:</strong> {info.tip}</p>}

      <h3 className="h3">Where it can grow</h3>
      <div className="seg" role="group" aria-label="Period">
        {["now", "2050"].map((p) => (
          <button key={p} type="button" className={`seg__btn${period === p ? " is-on" : ""}`}
                  aria-pressed={period === p} onClick={() => onPeriod(p)}>{p === "now" ? "Today" : "2050"}</button>
        ))}
      </div>
      <p className="muted">
        {rangeState === "loading" ? "Drawing the range on the map..." :
         rangeState === "error" ? "Could not load the range map." :
         "Green on the map shows suitable climate. Switch between today and 2050 to watch it shift."}
      </p>
      {here ? (
        <p className="here">
          At your pinned spot: <span className={`badge badge--${here.verdict}`}>{LABEL[here.verdict]}</span>{" "}
          <span className="muted">{Math.round(here.now * 100)}% now → {Math.round(here.in_2050 * 100)}% in 2050</span>
        </p>
      ) : <p className="muted">Click the map to see how it fares at a specific spot.</p>}
    </div>
  );
}
