import { useCallback, useState } from "react";
import { TileLayer } from "react-leaflet";
import { GoogleMutantLayer } from "./GoogleMutantLayer";

const osm = (
  <TileLayer
    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
  />
);

/**
 * Production-style path: Google Maps JavaScript basemap when VITE_GOOGLE_MAPS_API_KEY is set.
 * Default (no key): OpenStreetMap, no billing.
 */
export function BasemapLayer() {
  const googleKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY?.trim();
  const [tryGoogle, setTryGoogle] = useState(Boolean(googleKey));

  const onGoogleError = useCallback(() => setTryGoogle(false), []);

  if (!googleKey || !tryGoogle) {
    return osm;
  }

  return <GoogleMutantLayer apiKey={googleKey} onLoadError={onGoogleError} />;
}
