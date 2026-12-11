import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef, useState } from "react";

const STYLE = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "© OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

/** One square per grid cell, carrying its suitability now and in 2050. */
export function rangeToGeoJSON(range) {
  const h = (range?.step ?? 0.5) / 2;
  return {
    type: "FeatureCollection",
    features: (range?.cells ?? []).map(([x, y, now, later]) => ({
      type: "Feature",
      properties: { now, "2050": later },
      geometry: { type: "Polygon", coordinates: [[[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h], [x - h, y - h]]] },
    })),
  };
}

const colour = (key) => ["interpolate", ["linear"], ["get", key], 0.3, "rgba(47,107,58,0)", 0.5, "rgba(120,190,110,0.45)", 0.8, "rgba(30,110,50,0.75)", 1, "rgba(10,80,35,0.9)"];

export default function Map({ onPick, at = null, flyKey = 0, dark = false, range = null, period = "now" }) {
  const el = useRef(null);
  const marker = useRef(null);
  const map = useRef(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const wide = window.innerWidth > 800; // on desktop the panel floats over the right side of the map
    const m = new maplibregl.Map({ container: el.current, style: STYLE, attributionControl: false, center: [28, -19], zoom: 4.2, padding: { right: wide ? 470 : 0, left: 0, top: 0, bottom: 0 } });
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-left");
    m.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-left");
    m.on("load", () => {
      m.addSource("range", { type: "geojson", data: rangeToGeoJSON(null) });
      m.addLayer({ id: "range", type: "fill", source: "range", paint: { "fill-color": colour("now"), "fill-antialias": false } });
      setReady(true);
    });
    m.on("click", (e) => {
      const p = e.lngLat.wrap(); // panning across the date line must not give longitudes beyond 180
      onPick(p.lng, p.lat);
    });
    return () => { setReady(false); m.remove(); };
  }, [onPick]);

  useEffect(() => { // the pin follows the app's pinned point, wherever it was set (click, GPS, link)
    marker.current?.remove();
    marker.current = null;
    if (at && map.current) marker.current = new maplibregl.Marker({ color: "#2f6b3a" }).setLngLat(at).addTo(map.current);
  }, [at, ready]);

  useEffect(() => {
    if (flyKey && at && map.current) map.current.easeTo({ center: at, zoom: Math.max(map.current.getZoom(), 6), duration: 900 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [flyKey]);

  useEffect(() => {
    if (!ready) return;
    map.current.setPaintProperty("osm", "raster-brightness-max", dark ? 0.55 : 1);
    map.current.setPaintProperty("osm", "raster-saturation", dark ? -0.4 : -0.35);
  }, [ready, dark]);

  useEffect(() => {
    if (ready) map.current.getSource("range").setData(rangeToGeoJSON(range));
  }, [ready, range]);

  useEffect(() => {
    if (ready) map.current.setPaintProperty("range", "fill-color", colour(period));
  }, [ready, period]);

  return <div ref={el} className="map" />;
}
