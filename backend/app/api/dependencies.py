from functools import lru_cache
from app.services.embedding import EmbeddingService
from app.services.ranking import RankingService
from app.services.places_api import PlacesAPIService
from app.services.user_preference import UserPreferenceService


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache
def get_ranking_service() -> RankingService:
    return RankingService()


@lru_cache
def get_places_service() -> PlacesAPIService:
    return PlacesAPIService()


@lru_cache
def get_user_preference_service() -> UserPreferenceService:
    return UserPreferenceService()
