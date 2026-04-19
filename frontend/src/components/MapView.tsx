import { useEffect, useRef, useMemo } from "react";
import { MapContainer, Marker, Popup, Circle, useMap } from "react-leaflet";
import L from "leaflet";
import type { VenueSearchResult } from "../types";
import { BasemapLayer } from "./BasemapLayer";

// Fix Leaflet default marker icon path issue
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

const selectedIcon = new L.Icon({
  iconUrl: markerIcon,
  iconRetinaUrl: markerIcon2x,
  shadowUrl: markerShadow,
  iconSize: [30, 46],
  iconAnchor: [15, 46],
  popupAnchor: [0, -46],
  className: "selected-marker",
});

interface Props {
  results: VenueSearchResult[];
  center: [number, number];
  radiusKm: number;
  selectedId: number | null;
  onSelect: (id: number) => void;
}

function FlyToSelected({ selectedId, results }: { selectedId: number | null; results: VenueSearchResult[] }) {
  const map = useMap();
  useEffect(() => {
    if (selectedId) {
      const venue = results.find((r) => r.id === selectedId);
      if (venue) {
        map.flyTo([venue.lat, venue.lng], Math.max(map.getZoom(), 15), { duration: 0.5 });
      }
    }
  }, [selectedId, results, map]);
  return null;
}

export function MapView({ results, center, radiusKm, selectedId, onSelect }: Props) {
  const mapRef = useRef<L.Map | null>(null);

  const bounds = useMemo(() => {
    if (results.length === 0) return null;
    const lats = results.map((r) => r.lat);
    const lngs = results.map((r) => r.lng);
    return L.latLngBounds(
      [Math.min(...lats) - 0.005, Math.min(...lngs) - 0.005],
      [Math.max(...lats) + 0.005, Math.max(...lngs) + 0.005],
    );
  }, [results]);

  useEffect(() => {
    if (bounds && mapRef.current && !selectedId) {
      mapRef.current.fitBounds(bounds, { padding: [30, 30] });
    }
  }, [bounds, selectedId]);

  return (
    <MapContainer
      center={center}
      zoom={13}
      className="h-full w-full rounded-lg"
      ref={mapRef}
    >
      <BasemapLayer />
      <Circle
        center={center}
        radius={radiusKm * 1000}
        pathOptions={{ color: "#0c8ee7", fillColor: "#0c8ee7", fillOpacity: 0.05, weight: 1 }}
      />
      {results.map((venue) => (
        <Marker
          key={venue.id}
          position={[venue.lat, venue.lng]}
          icon={venue.id === selectedId ? selectedIcon : new L.Icon.Default()}
          eventHandlers={{ click: () => onSelect(venue.id) }}
        >
          <Popup>
            <div className="text-sm">
              <strong>{venue.name}</strong>
              <br />
              <span className="text-gray-500">{venue.category}</span>
              <br />
              <span className="text-brand-600 font-semibold">Score: {(venue.score * 100).toFixed(0)}</span>
              {" · "}
              {venue.distance_km.toFixed(1)} km
            </div>
          </Popup>
        </Marker>
      ))}
      <FlyToSelected selectedId={selectedId} results={results} />
    </MapContainer>
  );
}
