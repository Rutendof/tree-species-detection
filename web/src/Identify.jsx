import { useState } from "react";
import { identifyPhoto } from "./api.js";

export default function Identify() {
  const [state, setState] = useState({ status: "idle" });

  async function onFile(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setState({ status: "loading" });
    try {
      setState({ status: "done", result: await identifyPhoto(file) });
    } catch (err) {
      setState({ status: "error", message: err.message });
    }
  }

  const { status, result, message } = state;
  return (
    <div>
      <label className="upload">
        <input type="file" accept="image/jpeg,image/png,image/webp" onChange={onFile} />
        <span>Upload a leaf or bark photo</span>
      </label>
      {status === "loading" && <p className="muted">Looking closely...</p>}
      {status === "error" && <p className="error" role="alert">{message}</p>}
      {status === "done" && (
        <div>
          {result.abstain ? (
            <p className="unsure" role="status">
              Not sure. {result.reason} Closest guesses are listed below, but please ask an expert.
            </p>
          ) : (
            <p className="match">Most likely: <strong>{result.top[0].name}</strong></p>
          )}
          <ul className="rows">
            {result.top.map((t) => (
              <li key={t.name} className="row">
                <div className="row__head">
                  <span className="row__name">{t.name}</span>
                  <span className="muted">{Math.round(t.confidence * 100)}%</span>
                </div>
                <div className="bar"><span className="bar__fill bar__fill--now" style={{ width: `${Math.round(t.confidence * 100)}%` }} /></div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
