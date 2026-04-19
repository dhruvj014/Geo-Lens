from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class VenueBase(BaseModel):
    name: str
    description: str
    category: str
    address: Optional[str] = None
    lat: float
    lng: float
    rating: float = 0.0
    price_level: int = 1


class VenueCreate(VenueBase):
    place_id: Optional[str] = None


class VenueResponse(VenueBase):
    id: int
    place_id: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class VenueSearchResult(VenueResponse):
    score: float = 0.0
    semantic_score: float = 0.0
    distance_score: float = 0.0
    preference_score: float = 0.0
    distance_km: float = 0.0
