from fastapi import APIRouter
from app.api.routes import search, venues, users, metrics

router = APIRouter(prefix="/api")
router.include_router(search.router, tags=["search"])
router.include_router(venues.router, tags=["venues"])
router.include_router(users.router, tags=["users"])
router.include_router(metrics.router, tags=["metrics"])
