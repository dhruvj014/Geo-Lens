from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_SetSRID, ST_MakePoint
from app.database import get_db
from app.models.venue import Venue
from app.schemas.venue import VenueResponse, VenueCreate
from app.services.embedding import EmbeddingService
from app.services.places_api import PlacesAPIService
from app.api.dependencies import get_embedding_service, get_places_service

router = APIRouter(prefix="/venues")


@router.get("/{venue_id}", response_model=VenueResponse)
async def get_venue(venue_id: int, db: AsyncSession = Depends(get_db)):
    venue = await db.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")
    return venue


@router.get("/", response_model=list[VenueResponse])
async def list_venues(
    skip: int = 0,
    limit: int = 50,
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    q = select(Venue)
    if category:
        q = q.where(Venue.category == category)
    q = q.offset(skip).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/stats/count")
async def venue_count(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(func.count(Venue.id)))
    count = result.scalar()
    result2 = await db.execute(select(Venue.category, func.count(Venue.id)).group_by(Venue.category))
    by_category = {row[0]: row[1] for row in result2.fetchall()}
    return {"total": count, "by_category": by_category}


@router.post("/ingest", response_model=dict)
async def ingest_from_places(
    lat: float,
    lng: float,
    radius_m: int = 5000,
    keyword: str = "",
    db: AsyncSession = Depends(get_db),
    places_svc: PlacesAPIService = Depends(get_places_service),
    emb_svc: EmbeddingService = Depends(get_embedding_service),
):
    if not places_svc.enabled:
        raise HTTPException(status_code=400, detail="Google Places API key not configured")

    raw_places = await places_svc.search_nearby(lat, lng, radius_m, keyword)
    added = 0
    for raw in raw_places:
        parsed = places_svc.parse_place(raw)
        existing = await db.execute(select(Venue).where(Venue.place_id == parsed["place_id"]))
        if existing.scalar_one_or_none():
            continue

        desc = f"{parsed['name']} - {parsed['category']} - {parsed['description']}"
        embedding = emb_svc.encode(desc)

        venue = Venue(
            place_id=parsed["place_id"],
            name=parsed["name"],
            description=parsed["description"],
            category=parsed["category"],
            address=parsed["address"],
            lat=parsed["lat"],
            lng=parsed["lng"],
            geom=f"SRID=4326;POINT({parsed['lng']} {parsed['lat']})",
            rating=parsed["rating"],
            price_level=parsed["price_level"],
            embedding=embedding.tolist(),
        )
        db.add(venue)
        added += 1

    await db.commit()
    return {"ingested": added, "total_fetched": len(raw_places)}
