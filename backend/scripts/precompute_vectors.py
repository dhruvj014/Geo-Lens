"""Precompute user preference vectors from interaction history.

Usage: python -m scripts.precompute_vectors
Run from backend/ directory.
"""

import sys
import os
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models.user import User, UserInteraction
from app.models.venue import Venue

INTERACTION_WEIGHTS = {"view": 0.1, "like": 0.5, "visit": 0.8, "review": 1.0}

settings = get_settings()
engine = create_engine(settings.database_url_sync)


def compute_for_user(session: Session, user_id: int) -> np.ndarray | None:
    rows = (
        session.query(UserInteraction, Venue.embedding)
        .join(Venue, UserInteraction.venue_id == Venue.id)
        .filter(UserInteraction.user_id == user_id)
        .filter(Venue.embedding.isnot(None))
        .all()
    )

    if not rows:
        return None

    dim = settings.embedding_dim
    weighted_sum = np.zeros(dim, dtype=np.float32)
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

    pref = weighted_sum / total_weight
    norm = np.linalg.norm(pref)
    if norm > 0:
        pref /= norm
    return pref


def main():
    start = time.time()
    with Session(engine) as session:
        users = session.query(User).all()
        print(f"Precomputing preference vectors for {len(users)} users...")

        for user in users:
            vec = compute_for_user(session, user.id)
            if vec is not None:
                user.preference_vector = vec.tolist()
                print(f"  {user.username}: computed ({vec.shape[0]}-dim vector)")
            else:
                print(f"  {user.username}: no interactions with embedded venues")

        session.commit()

    elapsed = time.time() - start
    print(f"\nDone in {elapsed:.2f}s")


if __name__ == "__main__":
    main()
