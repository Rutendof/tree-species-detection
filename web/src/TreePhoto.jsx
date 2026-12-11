import { useState } from "react";
import { coverOf, photoUrl, treeInfo } from "./trees.js";

/** A tree's cover photo, with a leaf-green tile as the fallback if it cannot load. */
export default function TreePhoto({ name, photo, className = "" }) {
  const [failed, setFailed] = useState(false);
  const p = photo || coverOf(name);
  const label = treeInfo(name).common;
  if (!p || failed) {
    return <div className={`tphoto tphoto--empty ${className}`} role="img" aria-label={label}>{label[0]}</div>;
  }
  return (
    <img className={`tphoto ${className}`} src={photoUrl(p.file)} alt={label} loading="lazy"
         onError={() => setFailed(true)} />
  );
}
