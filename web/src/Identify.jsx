import { useEffect, useRef, useState } from "react";
import { identifyPhoto } from "./api.js";
import TreePhoto from "./TreePhoto.jsx";
import { makeThumb } from "./thumb.js";
import { prepareForUpload } from "./prepare.js";
import examples from "./data/examples.json";
import { Camera } from "./Icons.jsx";
import { allTrees, treeInfo } from "./trees.js";

const MAX_BYTES = 40 * 1024 * 1024; // sanity cap on what we will try to read; it is shrunk before upload

const dayTree = () => {
  const trees = allTrees();
  return trees[Math.floor(Date.now() / 86400000) % trees.length];
};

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
    if (file.size > MAX_BYTES) { setState({ status: "error", message: "That photo is too large to read. Choose a smaller one, or take a new picture." }); return; }
    setExample(ex);
    const id = ++latest.current;
    setPreview(URL.createObjectURL?.(file) ?? null);
    setRefIdx(0);
    setSavedId(false);
    makeThumb(file).then((t) => id === latest.current && setThumb(t));
    setState({ status: "loading" });
    try {
      const result = await identifyPhoto(await prepareForUpload(file));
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
          <h2 className="welcome__title">Identify a tree from a photo</h2>
          <p className="welcome__sub">Upload a picture of a leaf, the bark or the whole tree. The app only knows 20 Southern African species and compares your photo with those, tells you how sure it is, and then shows where that tree can still grow in 2050.</p>
          <button type="button" className="daytree" onClick={() => onOpen(dayTree().name)}>
            <TreePhoto name={dayTree().name} fit="contain" className="daytree__img" />
            <span className="daytree__cap"><span className="h3">Tree of the day</span><strong>{dayTree().common}</strong><em className="sci">{dayTree().name}</em></span>
          </button>
        </div>
      )}
      {!preview && (
        <div className={`upload${drag ? " upload--drag" : ""}`}
             onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}>
          <Camera size={26} />
          <span className="upload__title">Identify a tree</span>
          <span className="muted">Drop a photo here, or choose how to add one. Only the 20 species in the Guide can be recognised.</span>
          <span className="upload__actions">
            <label className="btn btn--primary">
              <input type="file" accept="image/*" capture="environment" onChange={onFile} />
              Take a photo
            </label>
            <label className="btn">
              <input type="file" accept="image/*" onChange={onFile} />
              Upload a photo
            </label>
          </span>
        </div>
      )}
      {!preview && (
        <div className="examples">
          <span className="muted">No photo handy? Try one of ours:</span>
          {examples.map((ex) => (
            <button key={ex.name} type="button" className="textlink" onClick={() => tryExample(ex)}>{treeInfo(ex.name).common}</button>
          ))}
        </div>
      )}
      {preview && (
        <label className="retake">
          <input type="file" accept="image/*" onChange={onFile} />
          Try another photo
        </label>
      )}
      {status === "loading" && (
        <div className="scan" role="status">
          {preview && <img className="scan__img" src={preview} alt="Your photo" />}
          <div className="scan__bar" aria-hidden="true"><span /></div>
          <p className="scan__text">Comparing with 20 species...</p>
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
              <figcaption>{result.level === "other" ? "Closest look-alike" : result.abstain ? "Closest match" : "Reference"} · tap to flip</figcaption>
            </figure>
          </div>
          {example && (
            <p className="credit">Example (a held-out test photo): {example.creator} · <a href={example.licenseUrl} target="_blank" rel="noreferrer">{example.license}</a> · <a href={example.source} target="_blank" rel="noreferrer">iNaturalist</a></p>
          )}
          {result.level === "other" ? (
            <p className="unsure" role="status">
              This looks like a tree this app does not know. It only recognises 20 Southern African species. The closest ones
              are listed below, but treat them as look-alikes, not as an answer, and ask an expert.
            </p>
          ) : result.abstain ? (
            <p className="unsure" role="status">
              Not sure. {result.reason} Closest guesses are listed below. Compare them with your photo, and please ask an expert.
            </p>
          ) : result.level === "possible" ? (
            <>
              <p className="match">Possible match: <strong>{info.common}</strong> <em className="sci">{best.name}</em>
                <span className="conf conf--low">{Math.round(best.confidence * 100)}% sure</span></p>
              <p className="unsure" role="status">
                Not certain. This app only knows 20 Southern African species, so a different tree is still matched to the
                closest one. Flip the reference photo and compare leaves, bark and shape before you trust this.
              </p>
            </>
          ) : (
            <p className="match">Most likely: <strong>{info.common}</strong> <em className="sci">{best.name}</em>
              <span className="conf">{Math.round(best.confidence * 100)}% sure</span></p>
          )}
          <button type="button" className="btn btn--primary btn--wide" onClick={() => onOpen(best.name)}>
            {result.level === "other" ? `See where ${info.common} grows (closest look-alike)` : result.abstain ? "See the closest match" : result.level === "possible" ? `See where ${info.common} would grow` : `See where ${info.common} grows`}
          </button>
          {onSave && !result.abstain && result.level !== "possible" && (
            <button type="button" className="btn btn--wide" disabled={savedId}
                    onClick={() => { onSave({ name: best.name, confidence: best.confidence, thumb }); setSavedId(true); }}>
              {savedId ? "Saved to journal" : "Save to my journal"}
            </button>
          )}
          <ul className="list">
            {result.top.map((t) => (
              <li key={t.name}>
                <button type="button" className="entry" onClick={() => onOpen(t.name)}>
                  <TreePhoto name={t.name} className="entry__thumb" />
                  <span className="entry__main">
                    <span className="entry__head">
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
