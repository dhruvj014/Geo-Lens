import numpy as np
from dataclasses import dataclass
from app.config import get_settings


@dataclass
class RankedVenue:
    venue_id: int
    score: float
    semantic_score: float
    distance_score: float
    preference_score: float
    distance_km: float


class RankingService:
    """Hybrid ranking combining semantic similarity, distance, and user preferences.

    Score = w_s * semantic + w_d * distance_score + w_p * preference_score

    - semantic: cosine similarity between query embedding and venue embedding
    - distance_score: 1 - (distance_km / radius_km), clamped to [0, 1]
    - preference_score: dot product of user preference vector with venue embedding
    """

    def __init__(self):
        settings = get_settings()
        self.w_semantic = settings.weight_semantic
        self.w_distance = settings.weight_distance
        self.w_preference = settings.weight_preference

    def rank(
        self,
        venue_ids: list[int],
        query_embedding: np.ndarray,
        venue_embeddings: np.ndarray,
        distances_km: np.ndarray,
        radius_km: float,
        user_pref_vector: np.ndarray | None = None,
        limit: int = 20,
    ) -> list[RankedVenue]:
        n = len(venue_ids)
        if n == 0:
            return []

        # Semantic scores (dot product of L2-normalized vectors = cosine similarity)
        semantic_scores = venue_embeddings @ query_embedding
        # Clamp to [0, 1] since we only want positive similarity
        semantic_scores = np.clip(semantic_scores, 0, 1)

        # Distance scores: closer = higher score
        distance_scores = np.clip(1.0 - (distances_km / radius_km), 0, 1)

        # User preference scores
        if user_pref_vector is not None:
            pref_scores = venue_embeddings @ user_pref_vector
            pref_scores = np.clip(pref_scores, 0, 1)
        else:
            pref_scores = np.zeros(n, dtype=np.float32)

        # Hybrid score
        final = (
            self.w_semantic * semantic_scores
            + self.w_distance * distance_scores
            + self.w_preference * pref_scores
        )

        # Sort descending
        top_indices = np.argsort(-final)[:limit]

        results = []
        for i in top_indices:
            results.append(RankedVenue(
                venue_id=venue_ids[i],
                score=round(float(final[i]), 4),
                semantic_score=round(float(semantic_scores[i]), 4),
                distance_score=round(float(distance_scores[i]), 4),
                preference_score=round(float(pref_scores[i]), 4),
                distance_km=round(float(distances_km[i]), 3),
            ))
        return results
