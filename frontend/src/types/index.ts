export interface Venue {
  id: number;
  place_id: string | null;
  name: string;
  description: string;
  category: string;
  address: string | null;
  lat: number;
  lng: number;
  rating: number;
  price_level: number;
}

export interface VenueSearchResult extends Venue {
  score: number;
  semantic_score: number;
  distance_score: number;
  preference_score: number;
  distance_km: number;
}

export interface SearchMetrics {
  total_candidates: number;
  results_returned: number;
  embedding_ms: number;
  retrieval_ms: number;
  ranking_ms: number;
  total_ms: number;
  cache_hit: boolean;
}

export interface SearchResponse {
  results: VenueSearchResult[];
  metrics: SearchMetrics;
}

export interface SearchRequest {
  query: string;
  lat: number;
  lng: number;
  radius_km: number;
  user_id?: number;
  limit?: number;
}

export interface User {
  id: number;
  username: string;
  email: string;
  has_preferences: boolean;
}

export interface VenueStats {
  total: number;
  by_category: Record<string, number>;
}
