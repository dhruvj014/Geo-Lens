import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User, UserInteraction
from app.models.venue import Venue
from app.config import get_settings

# Weights for different interaction types when building preference vectors
INTERACTION_WEIGHTS = {
    "view": 0.1,
    "like": 0.5,
    "visit": 0.8,
    "review": 1.0,
}


class UserPreferenceService:
    """Computes and manages user preference vectors.

    A user's preference vector is a weighted average of embeddings
    from venues they've interacted with. Interaction types carry
    different weights (review > visit > like > view), and explicit
    ratings further scale the contribution.
    """

    def __init__(self):
        self.dim = get_settings().embedding_dim

    async def compute_preference_vector(self, db: AsyncSession, user_id: int) -> np.ndarray | None:
        query = (
            select(UserInteraction, Venue.embedding)
            .join(Venue, UserInteraction.venue_id == Venue.id)
            .where(UserInteraction.user_id == user_id)
            .where(Venue.embedding.isnot(None))
        )
        result = await db.execute(query)
        rows = result.all()

        if not rows:
            return None

        weighted_sum = np.zeros(self.dim, dtype=np.float32)
        total_weight = 0.0

        for interaction, embedding in rows:
            if embedding is None:
                continue
            vec = np.array(embedding, dtype=np.float32)
            w = INTERACTION_WEIGHTS.get(interaction.interaction_type, 0.1)
            if interaction.rating is not None:
                w *= interaction.rating / 5.0
            weighted_sum += w * vec
            total_weight += w

        if total_weight == 0:
            return None

        pref_vec = weighted_sum / total_weight
        norm = np.linalg.norm(pref_vec)
        if norm > 0:
            pref_vec /= norm
        return pref_vec

    async def update_stored_vector(self, db: AsyncSession, user_id: int) -> np.ndarray | None:
        vec = await self.compute_preference_vector(db, user_id)
        if vec is not None:
            user = await db.get(User, user_id)
            if user:
                user.preference_vector = vec.tolist()
                await db.commit()
        return vec
