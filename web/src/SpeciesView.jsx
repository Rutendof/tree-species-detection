import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Back, Link as LinkIcon, Star } from "./Icons.jsx";
import Shift from "./Shift.jsx";
import TreePhoto from "./TreePhoto.jsx";
import { photoUrl, treeInfo } from "./trees.js";

const LABEL = { safe: "Safe bet", declining: "Declining by 2050", emerging: "Emerging by 2050", unsuitable: "Poor fit" };

/** One tree, field-guide style: a full-bleed photo, what to look for, and how it fares
 *  at the pinned spot now and in 2050. */
export default function SpeciesView({ name, outlook, period, onPeriod, onBack, rangeState, saved = false, onToggleSave = () => {}, onShare = () => {} }) {
  const info = treeInfo(name);
  const [i, setI] = useState(0);
  const [zoom, setZoom] = useState(false);
  useEffect(() => {
    if (!zoom) return undefined;
    const esc = (e) => e.key === "Escape" && setZoom(false);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [zoom]);
  const photo = info.photos[i];
  const here = outlook?.species.find((s) => s.name === name);
  return (
    <div className="species">
      <div className="toolbar">
        <button type="button" className="textbtn" onClick={onBack}><Back size={16} /> Back</button>
        <span>
          <button type="button" className={`textbtn${saved ? " is-on" : ""}`} aria-pressed={saved} onClick={() => onToggleSave(name)}>
            <Star size={16} filled={saved} /> {saved ? "Saved" : "Save"}
          </button>
          <button type="button" className="textbtn" onClick={onShare}><LinkIcon size={16} /> Share link</button>
        </span>
      </div>
      <figure className="specimen">
        <button type="button" className="specimen__open" aria-label="View the full photo" onClick={() => setZoom(true)}>
          <TreePhoto name={name} photo={photo} fit="contain" className="specimen__img" />
        </button>
        {photo && (
          <figcaption>
            <span>{photo.kind === "whole" ? "Whole tree" : "Close-up"} · tap to enlarge</span>
            <span>Photo: {photo.creator} · <a href={photo.licenseUrl} target="_blank" rel="noreferrer">{photo.license}</a> · <a href={photo.source} target="_blank" rel="noreferrer">iNaturalist</a></span>
          </figcaption>
        )}
      </figure>
      <div className="species__head">
        <h2 className="species__name">{info.common}</h2>
        <p className="species__sci">{name}</p>
      </div>
      {info.photos.length > 1 && (
        <div className="thumbs" role="tablist" aria-label="Photos">
          {info.photos.map((p, k) => (
            <button key={p.file} type="button" role="tab" aria-selected={k === i}
                    className={`thumbs__btn${k === i ? " is-on" : ""}`} onClick={() => setI(k)}>
              <img src={photoUrl(p.file)} alt="" loading="lazy" />
              <span className="thumbs__kind">{p.kind === "whole" ? "Tree" : "Close"}</span>
            </button>
          ))}
        </div>
      )}
      {info.tip && <div className="note-block"><h3 className="h3">Identifying features</h3><p className="tip"><strong>Look for:</strong> {info.tip}</p></div>}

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
        <div className="here">
          <Shift now={here.now} later={here.in_2050} label={info.common} />
          <p className="here__line"><span className={`verdict verdict--${here.verdict}`}>{LABEL[here.verdict]}</span>
            <span className="muted">At your pinned spot: {Math.round(here.now * 100)}% now → {Math.round(here.in_2050 * 100)}% in 2050</span></p>
        </div>
      ) : <p className="empty">Click the map to see how it fares at a specific spot.</p>}
      {zoom && photo && createPortal(
        <div className="lightbox" role="dialog" aria-label="Full photo" onClick={() => setZoom(false)}>
          <img src={photoUrl(photo.file)} alt={info.common} />
          <p>{photo.kind === "whole" ? "Whole tree" : "Close-up"} · Photo: {photo.creator} · {photo.license} · tap anywhere to close</p>
        </div>,
        document.body,
      )}
    </div>
  );
}