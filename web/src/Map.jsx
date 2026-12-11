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

export default function Map({ onPick, range = null, period = "now" }) {
  const el = useRef(null);
  const marker = useRef(null);
  const map = useRef(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const m = new maplibregl.Map({ container: el.current, style: STYLE, center: [28, -19], zoom: 4.2 });
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }));
    m.on("load", () => {
      m.addSource("range", { type: "geojson", data: rangeToGeoJSON(null) });
      m.addLayer({ id: "range", type: "fill", source: "range", paint: { "fill-color": colour("now"), "fill-antialias": false } });
      setReady(true);
    });
    m.on("click", (e) => {
      marker.current?.remove();
      const at = e.lngLat.wrap(); // panning across the date line must not give longitudes beyond 180
      marker.current = new maplibregl.Marker({ color: "#2f6b3a" }).setLngLat(at).addTo(m);
      onPick(at.lng, at.lat);
    });
    return () => { setReady(false); m.remove(); };
  }, [onPick]);

  useEffect(() => {
    if (ready) map.current.getSource("range").setData(rangeToGeoJSON(range));
  }, [ready, range]);

  useEffect(() => {
    if (ready) map.current.setPaintProperty("range", "fill-color", colour(period));
  }, [ready, period]);

  return <div ref={el} className="map" />;
}
