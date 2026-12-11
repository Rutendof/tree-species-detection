import { useCallback, useRef, useState } from "react";
import Guide from "./Guide.jsx";
import Identify from "./Identify.jsx";
import Map from "./Map.jsx";
import Outlook from "./Outlook.jsx";
import SpeciesView from "./SpeciesView.jsx";
import useOutlook from "./useOutlook.js";
import useRange from "./useRange.js";

const TABS = [["identify", "Identify"], ["plant", "Plant here"], ["guide", "Field guide"]];

export default function App() {
  const { state: outlook, pick } = useOutlook();
  const [tab, setTab] = useState("identify");
  const [focus, setFocus] = useState(null);
  const [period, setPeriod] = useState("now");
  const { range, status } = useRange(focus);

  const focusRef = useRef(null);
  focusRef.current = focus;
  // a map click shows its answer: stay on the open tree, otherwise jump to "Plant here"
  const onPick = useCallback((lon, lat) => {
    pick(lon, lat);
    if (!focusRef.current) setTab("plant");
  }, [pick]);

  const open = (name) => { setFocus(name); setPeriod("now"); };

  return (
    <div className="app">
      <header className="header">
        <h1>Tree Species Detection</h1>
        <p>Which tree is it, and which trees will still thrive here in 2050?</p>
      </header>
      <main className="layout">
        <section className="mapwrap">
          <Map onPick={onPick} range={range} period={period} />
          {focus && <div className="maplegend" aria-hidden="true">
            <span>Suitable climate: <strong>{period === "now" ? "today" : "2050"}</strong></span>
            <span className="maplegend__ramp" />
          </div>}
        </section>
        <aside className="panel">
          <nav className="tabs" role="tablist">
            {TABS.map(([id, label]) => (
              <button key={id} type="button" role="tab" aria-selected={tab === id && !focus}
                      className={`tabs__btn${tab === id && !focus ? " is-on" : ""}`}
                      onClick={() => { setTab(id); setFocus(null); }}>{label}</button>
            ))}
          </nav>
          {focus ? (
            <SpeciesView name={focus} outlook={outlook.data} period={period} onPeriod={setPeriod}
                         rangeState={status} onBack={() => setFocus(null)} />
          ) : tab === "identify" ? (
            <Identify onOpen={open} />
          ) : tab === "plant" ? (
            <>
              {outlook.at && <p className="muted">{outlook.at[1].toFixed(2)}°, {outlook.at[0].toFixed(2)}°</p>}
              <Outlook {...outlook} onOpen={open} />
            </>
          ) : (
            <Guide onOpen={open} />
          )}
        </aside>
      </main>
      <footer className="footer">
        Guidance only, not expert advice. Never eat or use a plant based on this app. Photos: iNaturalist observers (Creative Commons), credited on each photo.
        Climate: WorldClim 2.1. Sightings: GBIF. Map © OpenStreetMap contributors.
      </footer>
    </div>
  );
}
