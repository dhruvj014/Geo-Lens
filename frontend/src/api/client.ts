import type { SearchRequest, SearchResponse, User, VenueStats } from "../types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  search(req: SearchRequest): Promise<SearchResponse> {
    return request("/search", {
      method: "POST",
      body: JSON.stringify(req),
    });
  },

  getUsers(): Promise<User[]> {
    return request("/users/");
  },

  getVenueStats(): Promise<VenueStats> {
    return request("/venues/stats/count");
  },

  getMetrics(): Promise<Record<string, unknown>> {
    return request("/metrics/");
  },

  addInteraction(userId: number, venueId: number, type: string) {
    return request(`/users/${userId}/interactions`, {
      method: "POST",
      body: JSON.stringify({ venue_id: venueId, interaction_type: type }),
    });
  },
};
