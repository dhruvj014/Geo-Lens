from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.venue import VenueSearchResult


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(default=5.0, ge=0.1, le=50.0)
    user_id: Optional[int] = None
    limit: int = Field(default=20, ge=1, le=100)


class SearchMetrics(BaseModel):
    total_candidates: int
    results_returned: int
    embedding_ms: float
    retrieval_ms: float
    ranking_ms: float
    total_ms: float
    cache_hit: bool


class SearchResponse(BaseModel):
    results: list[VenueSearchResult]
    metrics: SearchMetrics
