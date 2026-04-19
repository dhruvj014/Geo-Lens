import { useState } from "react";
import { Layout } from "./components/Layout";
import { SearchBar } from "./components/SearchBar";
import { MapView } from "./components/MapView";
import { ResultList } from "./components/ResultList";
import { MetricsPanel } from "./components/MetricsPanel";
import { useSearch } from "./hooks/useSearch";

export default function App() {
  const { results, metrics, loading, error, search, selectedId, setSelectedId } = useSearch();
  const [center, setCenter] = useState<[number, number]>([40.758, -73.9855]);
  const [radiusKm, setRadiusKm] = useState(5);

  const handleSearch = (query: string, lat: number, lng: number, radius: number, userId?: number) => {
    setCenter([lat, lng]);
    setRadiusKm(radius);
    search(query, lat, lng, radius, userId);
  };

  return (
    <Layout>
      <div className="h-full flex flex-col p-4 gap-3">
        <SearchBar onSearch={handleSearch} loading={loading} />

        {error && (
          <div className="px-3 py-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-600 dark:text-red-400">
            {error}
          </div>
        )}

        <MetricsPanel metrics={metrics} />

        <div className="flex-1 grid grid-cols-5 gap-3 min-h-0">
          <div className="col-span-2 overflow-y-auto">
            <ResultList results={results} selectedId={selectedId} onSelect={setSelectedId} />
          </div>
          <div className="col-span-3 rounded-lg overflow-hidden border border-gray-100 dark:border-gray-800">
            <MapView
              results={results}
              center={center}
              radiusKm={radiusKm}
              selectedId={selectedId}
              onSelect={setSelectedId}
            />
          </div>
        </div>
      </div>
    </Layout>
  );
}
