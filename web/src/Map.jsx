import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef } from "react";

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

export default function Map({ onPick }) {
  const el = useRef(null);
  const marker = useRef(null);
  useEffect(() => {
    const map = new maplibregl.Map({ container: el.current, style: STYLE, center: [28, -19], zoom: 4.2 });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }));
    map.on("click", (e) => {
      marker.current?.remove();
      const at = e.lngLat.wrap(); // panning across the date line must not give longitudes beyond 180
      marker.current = new maplibregl.Marker({ color: "#2f6b3a" }).setLngLat(at).addTo(map);
      onPick(at.lng, at.lat);
    });
    return () => map.remove();
  }, [onPick]);
  return <div ref={el} className="map" />;
}
