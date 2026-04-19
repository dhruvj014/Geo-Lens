import httpx
from app.config import get_settings

PLACES_NEARBY_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
PLACE_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"


class PlacesAPIService:
    """Client for Google Places API. Only active when API key is configured."""

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.google_places_api_key
        self.enabled = settings.has_places_key

    async def search_nearby(
        self, lat: float, lng: float, radius_m: int = 5000, keyword: str = "", place_type: str = ""
    ) -> list[dict]:
        if not self.enabled:
            return []

        params = {
            "location": f"{lat},{lng}",
            "radius": radius_m,
            "key": self.api_key,
        }
        if keyword:
            params["keyword"] = keyword
        if place_type:
            params["type"] = place_type

        results = []
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(PLACES_NEARBY_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
            results.extend(data.get("results", []))

            # Follow up to 2 pages
            for _ in range(2):
                token = data.get("next_page_token")
                if not token:
                    break
                import asyncio
                await asyncio.sleep(2)  # Google requires a short delay
                params = {"pagetoken": token, "key": self.api_key}
                resp = await client.get(PLACES_NEARBY_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
                results.extend(data.get("results", []))

        return results

    def parse_place(self, raw: dict) -> dict:
        loc = raw.get("geometry", {}).get("location", {})
        return {
            "place_id": raw.get("place_id"),
            "name": raw.get("name", ""),
            "description": raw.get("vicinity", raw.get("formatted_address", "")),
            "category": (raw.get("types") or ["other"])[0],
            "address": raw.get("vicinity", ""),
            "lat": loc.get("lat", 0),
            "lng": loc.get("lng", 0),
            "rating": raw.get("rating", 0),
            "price_level": raw.get("price_level", 1),
        }
