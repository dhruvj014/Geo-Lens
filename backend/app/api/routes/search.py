import numpy as np
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.search import SearchRequest, SearchResponse, SearchMetrics
from app.schemas.venue import VenueSearchResult
from app.services.embedding import EmbeddingService
from app.services.ranking import RankingService
from app.services.cache import CacheService, get_redis
from app.services.user_preference import UserPreferenceService
from app.api.dependencies import get_embedding_service, get_ranking_service, get_user_preference_service
from app.utils.timing import Timer

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
async def search_venues(
    req: SearchRequest,
    db: AsyncSession = Depends(get_db),
    emb_svc: EmbeddingService = Depends(get_embedding_service),
    rank_svc: RankingService = Depends(get_ranking_service),
    pref_svc: UserPreferenceService = Depends(get_user_preference_service),
):
    timer = Timer()
    r = await get_redis()
    cache = CacheService(r)

    # Check full-result cache
    cached = await cache.get_search(req.query, req.lat, req.lng, req.radius_km)
    if cached:
        return SearchResponse(
            results=[VenueSearchResult(**v) for v in cached["results"]],
            metrics=SearchMetrics(**cached["metrics"], cache_hit=True),
        )

    # 1. Embed query
    with timer.measure("embedding"):
        query_vec = await cache.get_embedding(req.query)
        if query_vec is None:
            query_vec = emb_svc.encode(req.query)
            await cache.set_embedding(req.query, query_vec)

    # 2. PostGIS radius query — retrieve candidates with distance
    with timer.measure("retrieval"):
        radius_m = req.radius_km * 1000
        sql = text("""
            SELECT id, name, description, category, address, lat, lng,
                   rating, price_level, embedding, place_id,
                   ST_Distance(geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography) AS dist_m
            FROM venues
            WHERE ST_DWithin(geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, :radius)
              AND embedding IS NOT NULL
            ORDER BY dist_m
        """)
        result = await db.execute(sql, {"lat": req.lat, "lng": req.lng, "radius": radius_m})
        rows = result.fetchall()

    if not rows:
        return SearchResponse(
            results=[],
            metrics=SearchMetrics(
                total_candidates=0, results_returned=0,
                embedding_ms=timer.get("embedding"), retrieval_ms=timer.get("retrieval"),
                ranking_ms=0, total_ms=timer.total, cache_hit=False,
            ),
        )

    # 3. Build numpy arrays for ranking
    venue_ids = [r.id for r in rows]
    venue_embeddings = np.array([r.embedding for r in rows], dtype=np.float32)
    distances_km = np.array([r.dist_m / 1000.0 for r in rows], dtype=np.float32)
    venue_map = {r.id: r for r in rows}

    # 4. Load user preference vector
    user_pref = None
    if req.user_id:
        user_pref = await cache.get_user_vector(req.user_id)
        if user_pref is None:
            user_pref = await pref_svc.compute_preference_vector(db, req.user_id)
            if user_pref is not None:
                await cache.set_user_vector(req.user_id, user_pref)

    # 5. Rank
    with timer.measure("ranking"):
        ranked = rank_svc.rank(
            venue_ids=venue_ids,
            query_embedding=query_vec,
            venue_embeddings=venue_embeddings,
            distances_km=distances_km,
            radius_km=req.radius_km,
            user_pref_vector=user_pref,
            limit=req.limit,
        )

    # 6. Build response
    results = []
    for rv in ranked:
        row = venue_map[rv.venue_id]
        results.append(VenueSearchResult(
            id=row.id,
            place_id=row.place_id,
            name=row.name,
            description=row.description,
            category=row.category,
            address=row.address,
            lat=row.lat,
            lng=row.lng,
            rating=row.rating,
            price_level=row.price_level,
            score=rv.score,
            semantic_score=rv.semantic_score,
            distance_score=rv.distance_score,
            preference_score=rv.preference_score,
            distance_km=rv.distance_km,
        ))

    metrics = SearchMetrics(
        total_candidates=len(rows),
        results_returned=len(results),
        embedding_ms=timer.get("embedding"),
        retrieval_ms=timer.get("retrieval"),
        ranking_ms=timer.get("ranking"),
        total_ms=timer.total,
        cache_hit=False,
    )

    # Cache the result
    await cache.set_search(req.query, req.lat, req.lng, req.radius_km, {
        "results": [r.model_dump() for r in results],
        "metrics": {k: v for k, v in metrics.model_dump().items() if k != "cache_hit"},
    })

    return SearchResponse(results=results, metrics=metrics)
