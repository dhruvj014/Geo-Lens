import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import { Loader } from "@googlemaps/js-api-loader";

type GoogleGrid = typeof L.gridLayer & {
  googleMutant: (options?: { type?: string; maxZoom?: number }) => L.GridLayer;
};

interface Props {
  apiKey: string;
  onLoadError?: () => void;
}

/**
 * Google Maps JavaScript API basemap (roadmap) via Leaflet.GridLayer.GoogleMutant.
 * Leave VITE_GOOGLE_MAPS_API_KEY unset to use free OpenStreetMap tiles instead.
 */
export function GoogleMutantLayer({ apiKey, onLoadError }: Props) {
  const map = useMap();
  const layerRef = useRef<L.GridLayer | null>(null);

  useEffect(() => {
    let cancelled = false;
    const loader = new Loader({ apiKey, version: "weekly" });

    loader
      .load()
      .then(async () => {
        if (cancelled) return;
        try {
          await import("leaflet.gridlayer.googlemutant");
          const gl = L.gridLayer as GoogleGrid;
          const layer = gl.googleMutant({ type: "roadmap", maxZoom: 24 });
          layer.addTo(map);
          layerRef.current = layer;
        } catch {
          if (!cancelled) onLoadError?.();
        }
      })
      .catch(() => {
        if (!cancelled) onLoadError?.();
      });

    return () => {
      cancelled = true;
      const lyr = layerRef.current;
      if (lyr) {
        map.removeLayer(lyr);
        layerRef.current = null;
      }
    };
  }, [apiKey, map, onLoadError]);

  return null;
}
