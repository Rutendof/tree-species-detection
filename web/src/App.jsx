import Identify from "./Identify.jsx";
import Map from "./Map.jsx";
import Outlook from "./Outlook.jsx";
import useOutlook from "./useOutlook.js";

export default function App() {
  const { state: outlook, pick: onPick } = useOutlook();

  return (
    <div className="app">
      <header className="header">
        <h1>Tree Species Detection</h1>
        <p>Which tree is it, and which trees will still thrive here in 2050?</p>
      </header>
      <main className="layout">
        <section className="mapwrap"><Map onPick={onPick} /></section>
        <aside className="panel">
          <h2>Plant for 2050</h2>
          {outlook.at && <p className="muted">{outlook.at[1].toFixed(2)}°, {outlook.at[0].toFixed(2)}°</p>}
          <Outlook {...outlook} />
          <h2 className="panel__split">Identify a tree</h2>
          <Identify />
        </aside>
      </main>
      <footer className="footer">
        Guidance only, not expert advice. Never eat or use a plant based on this app. Photos: iNaturalist observers (Creative Commons).
        Climate: WorldClim 2.1. Sightings: GBIF. Map © OpenStreetMap contributors.
      </footer>
    </div>
  );
}
