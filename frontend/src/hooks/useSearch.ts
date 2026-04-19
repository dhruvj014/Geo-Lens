import { useState, useCallback } from "react";
import { api } from "../api/client";
import type { SearchResponse, VenueSearchResult, SearchMetrics } from "../types";

interface SearchState {
  results: VenueSearchResult[];
  metrics: SearchMetrics | null;
  loading: boolean;
  error: string | null;
}

export function useSearch() {
  const [state, setState] = useState<SearchState>({
    results: [],
    metrics: null,
    loading: false,
    error: null,
  });
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const search = useCallback(
    async (query: string, lat: number, lng: number, radiusKm: number, userId?: number) => {
      setState((s) => ({ ...s, loading: true, error: null }));
      try {
        const data: SearchResponse = await api.search({
          query,
          lat,
          lng,
          radius_km: radiusKm,
          user_id: userId,
          limit: 30,
        });
        setState({ results: data.results, metrics: data.metrics, loading: false, error: null });
      } catch (e) {
        setState((s) => ({
          ...s,
          loading: false,
          error: e instanceof Error ? e.message : "Search failed",
        }));
      }
    },
    [],
  );

  return { ...state, search, selectedId, setSelectedId };
}
