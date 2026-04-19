/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Google Maps JavaScript API key for roadmap basemap; optional (OpenStreetMap when unset). */
  readonly VITE_GOOGLE_MAPS_API_KEY?: string;
}
