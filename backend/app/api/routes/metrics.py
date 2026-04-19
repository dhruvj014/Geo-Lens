from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import SearchLog
from app.models.venue import Venue
from app.models.user import User

router = APIRouter(prefix="/metrics")


@router.get("/")
async def get_metrics(db: AsyncSession = Depends(get_db)):
    venue_count = (await db.execute(select(func.count(Venue.id)))).scalar() or 0
    user_count = (await db.execute(select(func.count(User.id)))).scalar() or 0
    search_count = (await db.execute(select(func.count(SearchLog.id)))).scalar() or 0

    avg_latency = None
    cache_hit_rate = None
    if search_count > 0:
        avg_latency = (await db.execute(select(func.avg(SearchLog.latency_ms)))).scalar()
        cache_hits = (await db.execute(
            select(func.count(SearchLog.id)).where(SearchLog.cache_hit.is_(True))
        )).scalar() or 0
        cache_hit_rate = round(cache_hits / search_count * 100, 1)

    p50 = None
    p95 = None
    if search_count > 0:
        latencies_q = await db.execute(
            select(SearchLog.latency_ms).order_by(SearchLog.latency_ms)
        )
        latencies = [r[0] for r in latencies_q.fetchall()]
        if latencies:
            p50 = latencies[len(latencies) // 2]
            p95 = latencies[int(len(latencies) * 0.95)]

    return {
        "venue_count": venue_count,
        "user_count": user_count,
        "search_count": search_count,
        "avg_latency_ms": round(avg_latency, 2) if avg_latency else None,
        "cache_hit_rate_pct": cache_hit_rate,
        "p50_latency_ms": round(p50, 2) if p50 else None,
        "p95_latency_ms": round(p95, 2) if p95 else None,
    }
