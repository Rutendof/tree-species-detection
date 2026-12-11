import { useCallback, useEffect, useRef, useState } from "react";
import Guide from "./Guide.jsx";
import { Mark, Moon, Pin, Sun } from "./Icons.jsx";
import { buildHash, parseHash } from "./hashState.js";
import Identify from "./Identify.jsx";
import Map from "./Map.jsx";
import Outlook from "./Outlook.jsx";
import Saved from "./Saved.jsx";
import SpeciesView from "./SpeciesView.jsx";
import useOutlook from "./useOutlook.js";
import useRange from "./useRange.js";
import { cleanFavourites, cleanJournal } from "./sanitize.js";
import useStored from "./useStored.js";

const TABS = [["identify", "Identify"], ["plant", "Plant here"], ["guide", "Guide"], ["saved", "Saved"]];

function useTheme() {
  const [theme, setTheme] = useStored("tsd-theme", null, (v) => (v === "dark" || v === "light" ? v : null));
  const dark = theme ? theme === "dark" : window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  useEffect(() => { document.documentElement.dataset.theme = dark ? "dark" : "light"; }, [dark]);
  return [dark, () => setTheme(dark ? "light" : "dark")];
}

export default function App() {
  const { state: outlook, pick } = useOutlook();
  const start = useRef(parseHash(window.location.hash)).current;
  const [tab, setTab] = useState(start.tab);
  const [focus, setFocus] = useState(start.focus);
  const [period, setPeriod] = useState(start.period);
  const [flyKey, setFlyKey] = useState(0);
  const [toast, setToast] = useState("");
  const [dark, toggleTheme] = useTheme();
  const [favourites, setFavourites] = useStored("tsd-favourites", [], cleanFavourites);
  const [journal, setJournal] = useStored("tsd-journal", [], cleanJournal);
  const { range, status } = useRange(focus);

  const focusRef = useRef(focus);
  focusRef.current = focus;
  // a map click shows its answer: stay on the open tree, otherwise jump to "Plant here"
  const onPick = useCallback((lon, lat) => {
    pick(lon, lat);
    if (!focusRef.current) setTab("plant");
  }, [pick]);

  useEffect(() => { if (start.at) { pick(start.at[0], start.at[1]); setFlyKey(1); } }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { // keep the address bar a shareable link to what is on screen
    const h = buildHash({ tab, focus, period, at: outlook.at });
    window.history.replaceState(null, "", h || window.location.pathname + window.location.search);
  }, [tab, focus, period, outlook.at]);

  const say = (msg) => { setToast(msg); setTimeout(() => setToast(""), 2600); };
  const open = (name) => { setFocus(name); setPeriod("now"); };
  const share = async () => {
    try { await navigator.clipboard.writeText(window.location.href); say("Link copied"); }
    catch { say("Copy the link from the address bar"); }
  };
  const toggleFav = (name) => setFavourites((f) => (f.includes(name) ? f.filter((n) => n !== name) : [...f, name]));
  const saveSighting = (s) => {
    setJournal((j) => [{ ...s, id: Date.now(), date: new Date().toISOString(), at: outlook.at }, ...j].slice(0, 30));
    say("Saved to your journal");
  };
  const locate = () => {
    if (!navigator.geolocation) return say("Location is not available on this device");
    navigator.geolocation.getCurrentPosition(
      (p) => { pick(p.coords.longitude, p.coords.latitude); setFlyKey((k) => k + 1); if (!focusRef.current) setTab("plant"); },
      () => say("Could not get your location. Allow location access, or click the map."),
      { timeout: 10000 },
    );
  };
  const clearAll = () => { if (window.confirm("Remove your saved trees and journal from this device?")) { setFavourites([]); setJournal([]); } };

  return (
    <div className="app">
      <header className="header">
        <Mark />
        <div className="header__text">
          <h1>Tree Species Detection</h1>
          <p>Southern Africa · 20 species</p>
        </div>
        <button type="button" className="icon" onClick={toggleTheme} aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}>
          {dark ? <Sun /> : <Moon />}
        </button>
      </header>
      <main className="layout">
        <section className="mapwrap">
          <Map onPick={onPick} at={outlook.at} flyKey={flyKey} dark={dark} range={range} period={period} />
          <div className="mapstack">
            <button type="button" className="locate" onClick={locate}><Pin size={16} /> Use my location</button>
            {focus && <div className="maplegend" aria-hidden="true">
              <span>Suitable climate: <strong>{period === "now" ? "today" : "2050"}</strong></span>
              <span className="maplegend__ramp" />
              <span className="maplegend__ends"><span>less</span><span>more</span></span>
            </div>}
          </div>
        </section>
        <aside className="panel">
          <nav className="tabs" role="tablist">
            {TABS.map(([id, label]) => (
              <button key={id} type="button" role="tab" aria-selected={tab === id && !focus}
                      className={`tabs__btn${tab === id && !focus ? " is-on" : ""}`}
                      onClick={() => { setTab(id); setFocus(null); }}>
                {label}{id === "saved" && favourites.length + journal.length > 0 ? <span className="count">{favourites.length + journal.length}</span> : null}
              </button>
            ))}
          </nav>
          {focus ? (
            <SpeciesView name={focus} outlook={outlook.data} period={period} onPeriod={setPeriod} rangeState={status}
                         onBack={() => setFocus(null)} saved={favourites.includes(focus)} onToggleSave={toggleFav} onShare={share} />
          ) : tab === "identify" ? (
            <Identify onOpen={open} onSave={saveSighting} />
          ) : tab === "plant" ? (
            <>
              {outlook.at && <p className="muted">{outlook.at[1].toFixed(2)}°, {outlook.at[0].toFixed(2)}° · <button type="button" className="link link--inline" onClick={share}>Share this spot</button></p>}
              <Outlook {...outlook} onOpen={open} />
            </>
          ) : tab === "guide" ? (
            <Guide onOpen={open} outlook={outlook.data} />
          ) : (
            <Saved favourites={favourites} journal={journal} onOpen={open} onClear={clearAll}
                   onRemoveJournal={(id) => setJournal((j) => j.filter((x) => x.id !== id))} />
          )}
          <footer className="footer">
            Guidance only, not expert advice. Never eat or use a plant based on this app. Photos: iNaturalist observers (Creative Commons), credited on each photo.
            Climate: WorldClim 2.1. Sightings: GBIF. Map © OpenStreetMap contributors.
          </footer>
        </aside>
      </main>
      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
