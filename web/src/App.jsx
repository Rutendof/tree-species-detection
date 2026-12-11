import { useCallback, useState } from "react";
import { getOutlook } from "./api.js";
import Identify from "./Identify.jsx";
import Map from "./Map.jsx";
import Outlook from "./Outlook.jsx";

export default function App() {
  const [outlook, setOutlook] = useState({ data: null, error: null, loading: false, at: null });

  const onPick = useCallback(async (lon, lat) => {
    setOutlook({ data: null, error: null, loading: true, at: [lon, lat] });
    try {
      setOutlook({ data: await getOutlook(lon.toFixed(4), lat.toFixed(4)), error: null, loading: false, at: [lon, lat] });
    } catch (error) {
      setOutlook({ data: null, error, loading: false, at: [lon, lat] });
    }
  }, []);

  return (
    <div className="app">
      <header className="header">
        <h1>Miti</h1>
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
