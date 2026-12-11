import { useState } from "react";
import { coverOf, photoUrl, treeInfo } from "./trees.js";

/** A tree's photo, with a leaf-green tile as the fallback if it cannot load.
 *  fit="contain" shows the whole picture uncropped over a blurred copy of itself. */
export default function TreePhoto({ name, photo, className = "", fit = "cover", src = null, alt = null }) {
  const [failed, setFailed] = useState(false);
  const p = photo || coverOf(name);
  const label = alt || treeInfo(name).common;
  const url = src || (p ? photoUrl(p.file) : null);
  if (!url || failed) {
    return <div className={`tphoto tphoto--empty ${className}`} role="img" aria-label={label}>{label[0]}</div>;
  }
  if (fit === "contain") {
    return (
      <div className={`fit ${className}`}>
        <img className="fit__bg" src={url} alt="" aria-hidden="true" />
        <img className="fit__img" src={url} alt={label} loading="lazy" onError={() => setFailed(true)} />
      </div>
    );
  }
  return <img className={`tphoto ${className}`} src={url} alt={label} loading="lazy" onError={() => setFailed(true)} />;
}
