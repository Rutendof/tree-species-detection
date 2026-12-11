import { useEffect, useRef, useState } from "react";
import { identifyPhoto } from "./api.js";
import TreePhoto from "./TreePhoto.jsx";
import { makeThumb } from "./thumb.js";
import examples from "./data/examples.json";
import { allTrees, treeInfo } from "./trees.js";

export default function Identify({ onOpen = () => {}, onSave = null }) {
  const [state, setState] = useState({ status: "idle" });
  const [preview, setPreview] = useState(null);
  const [refIdx, setRefIdx] = useState(0);
  const [drag, setDrag] = useState(false);
  const latest = useRef(0);
  const [thumb, setThumb] = useState(null);
  const [savedId, setSavedId] = useState(false);
  const [example, setExample] = useState(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL?.(preview); }, [preview]);

  async function run(file, ex = null) {
    if (!file) return;
    setExample(ex);
    const id = ++latest.current;
    setPreview(URL.createObjectURL?.(file) ?? null);
    setRefIdx(0);
    setSavedId(false);
    makeThumb(file).then((t) => id === latest.current && setThumb(t));
    setState({ status: "loading" });
    try {
      const result = await identifyPhoto(file);
      if (id === latest.current) setState({ status: "done", result });
    } catch (err) {
      if (id === latest.current) setState({ status: "error", message: err.message });
    }
  }
  async function tryExample(ex) {
    try {
      const blob = await (await fetch(`${import.meta.env.BASE_URL}examples/${ex.file}`)).blob();
      run(new File([blob], ex.file, { type: blob.type || "image/jpeg" }), ex);
    } catch { setState({ status: "error", message: "Could not load the example photo." }); }
  }
  const onFile = (e) => { run(e.target.files?.[0]); e.target.value = ""; };
  const onDrop = (e) => { e.preventDefault(); setDrag(false); run(e.dataTransfer.files?.[0]); };

  const { status, result, message } = state;
  const best = result?.top?.[0];
  const info = best ? treeInfo(best.name) : null;
  return (
    <div>
      {!preview && (
        <div className="welcome">
          <div className="collage" aria-hidden="true">
            {allTrees().filter((_, k) => [0, 1, 5, 12, 11, 15].includes(k)).map((t, k) => (
              <TreePhoto key={t.name} name={t.name} className={`collage__img collage__img--${k}`} />
            ))}
          </div>
          <h2 className="welcome__title">Know the tree.<br />Plant for 2050.</h2>
          <p className="welcome__sub">Snap a leaf, bark or whole tree. Get the species, then see where it will still thrive as the climate shifts.</p>
        </div>
      )}
      {!preview && (
        <label className={`upload${drag ? " upload--drag" : ""}`}
               onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}>
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={onFile} />
          <span className="upload__icon" aria-hidden="true">🌿</span>
          <span className="upload__title">Upload a leaf, bark or whole-tree photo</span>
          <span className="muted">Drop it here, or tap to choose · on a phone you can take one now</span>
        </label>
      )}
      {!preview && (
        <div className="examples">
          <span className="muted">No photo handy? Try an example:</span>
          {examples.map((ex) => (
            <button key={ex.name} type="button" className="chip" onClick={() => tryExample(ex)}>{treeInfo(ex.name).common}</button>
          ))}
        </div>
      )}
      {preview && (
        <label className="retake">
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={onFile} />
          Try another photo
        </label>
      )}
      {status === "loading" && (
        <div className="scan" role="status">
          {preview && <img className="scan__img" src={preview} alt="Your photo" />}
          <div className="scan__line" aria-hidden="true" />
          <p className="scan__text">Looking closely...</p>
        </div>
      )}
      {status === "error" && <p className="error" role="alert">{message}</p>}
      {status === "done" && (
        <div className="result">
          <div className="compare">
            <figure>
              {preview ? <TreePhoto name={best.name} src={preview} alt="Your photo" fit="contain" className="compare__img" /> : <div className="tphoto tphoto--empty">?</div>}
              <figcaption>{example ? "Example photo" : "Your photo"}</figcaption>
            </figure>
            <figure>
              <button type="button" className="compare__swap" aria-label="Show another reference photo"
                      onClick={() => setRefIdx((refIdx + 1) % Math.max(info.photos.length, 1))}>
                <TreePhoto name={best.name} photo={info.photos[refIdx]} fit="contain" className="compare__img" />
              </button>
              <figcaption>{result.abstain ? "Closest match" : "Reference"} · tap to flip</figcaption>
            </figure>
          </div>
          {example && (
            <p className="credit">Example (a held-out test photo): {example.creator} · <a href={example.licenseUrl} target="_blank" rel="noreferrer">{example.license}</a> · <a href={example.source} target="_blank" rel="noreferrer">iNaturalist</a></p>
          )}
          {result.abstain ? (
            <p className="unsure" role="status">
              Not sure. {result.reason} Closest guesses are listed below. Compare them with your photo, and please ask an expert.
            </p>
          ) : (
            <p className="match">Most likely: <strong>{info.common}</strong> <em className="sci">{best.name}</em>
              <span className="conf">{Math.round(best.confidence * 100)}% sure</span></p>
          )}
          <button type="button" className="cta" onClick={() => onOpen(best.name)}>
            {result.abstain ? "See the closest match" : `See where ${info.common} grows`}
          </button>
          {onSave && !result.abstain && (
            <button type="button" className="pill pill--wide" disabled={savedId}
                    onClick={() => { onSave({ name: best.name, confidence: best.confidence, thumb }); setSavedId(true); }}>
              {savedId ? "✓ Saved to journal" : "＋ Save to my journal"}
            </button>
          )}
          <ul className="rows rows--photo">
            {result.top.map((t) => (
              <li key={t.name}>
                <button type="button" className="row row--btn" onClick={() => onOpen(t.name)}>
                  <TreePhoto name={t.name} className="row__thumb" />
                  <span className="row__main">
                    <span className="row__head">
                      <span><strong>{treeInfo(t.name).common}</strong> <em className="sci">{t.name}</em></span>
                      <span className="muted">{Math.round(t.confidence * 100)}%</span>
                    </span>
                    <span className="bar"><span className="bar__fill bar__fill--now" style={{ width: `${Math.round(t.confidence * 100)}%` }} /></span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <p className="note">{result.note}</p>
        </div>
      )}
    </div>
  );
}
