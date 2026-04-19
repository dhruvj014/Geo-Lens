import numpy as np
import pytest
from app.services.ranking import RankingService


@pytest.fixture
def ranker():
    svc = RankingService()
    svc.w_semantic = 0.5
    svc.w_distance = 0.3
    svc.w_preference = 0.2
    return svc


def _norm(v):
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


class TestRankingService:
    def test_empty_input_returns_empty(self, ranker):
        result = ranker.rank([], np.zeros(4), np.zeros((0, 4)), np.array([]), 5.0)
        assert result == []

    def test_semantic_dominance(self, ranker):
        """When distances are equal, semantic similarity should drive ranking."""
        query = _norm(np.array([1, 0, 0, 0], dtype=np.float32))
        # Venue A: similar to query; Venue B: orthogonal
        vecs = np.array([
            _norm([1, 0.1, 0, 0]),
            _norm([0, 1, 0, 0]),
        ], dtype=np.float32)
        dists = np.array([1.0, 1.0], dtype=np.float32)  # equal distance

        result = ranker.rank([1, 2], query, vecs, dists, 5.0)
        assert result[0].venue_id == 1
        assert result[0].semantic_score > result[1].semantic_score

    def test_distance_can_override_semantics(self, ranker):
        """A very close venue with lower semantic score can rank higher."""
        ranker.w_semantic = 0.3
        ranker.w_distance = 0.7
        query = _norm(np.array([1, 0, 0, 0], dtype=np.float32))
        vecs = np.array([
            _norm([0.7, 0.3, 0, 0]),  # moderate similarity
            _norm([0.9, 0.1, 0, 0]),  # high similarity
        ], dtype=np.float32)
        dists = np.array([0.1, 4.9], dtype=np.float32)  # A is very close, B is far

        result = ranker.rank([1, 2], query, vecs, dists, 5.0)
        assert result[0].venue_id == 1  # closer venue wins

    def test_user_preference_boost(self, ranker):
        """User preferences should boost venues aligned with user taste."""
        query = _norm(np.array([1, 0, 0, 0], dtype=np.float32))
        user_pref = _norm(np.array([0, 0, 1, 0], dtype=np.float32))

        vecs = np.array([
            _norm([0.8, 0, 0, 0]),     # matches query but not user pref
            _norm([0.7, 0, 0.5, 0]),   # slightly worse query match but aligns with pref
        ], dtype=np.float32)
        dists = np.array([1.0, 1.0], dtype=np.float32)

        # Without preferences
        result_no_pref = ranker.rank([1, 2], query, vecs, dists, 5.0)
        # With preferences
        result_with_pref = ranker.rank([1, 2], query, vecs, dists, 5.0, user_pref)

        # Venue 2 should get a preference boost
        v2_no_pref = next(r for r in result_no_pref if r.venue_id == 2)
        v2_with_pref = next(r for r in result_with_pref if r.venue_id == 2)
        assert v2_with_pref.score > v2_no_pref.score

    def test_scores_between_0_and_1(self, ranker):
        query = _norm(np.array([1, 0, 0, 0], dtype=np.float32))
        vecs = np.array([_norm([1, 0, 0, 0])], dtype=np.float32)
        dists = np.array([0.0], dtype=np.float32)

        result = ranker.rank([1], query, vecs, dists, 5.0)
        assert 0 <= result[0].score <= 1.0
        assert 0 <= result[0].semantic_score <= 1.0
        assert 0 <= result[0].distance_score <= 1.0

    def test_limit_respected(self, ranker):
        n = 50
        query = _norm(np.random.randn(4).astype(np.float32))
        vecs = np.random.randn(n, 4).astype(np.float32)
        for i in range(n):
            vecs[i] = _norm(vecs[i])
        dists = np.random.uniform(0, 5, n).astype(np.float32)

        result = ranker.rank(list(range(n)), query, vecs, dists, 5.0, limit=10)
        assert len(result) == 10

    def test_results_sorted_descending(self, ranker):
        n = 20
        query = _norm(np.random.randn(4).astype(np.float32))
        vecs = np.random.randn(n, 4).astype(np.float32)
        for i in range(n):
            vecs[i] = _norm(vecs[i])
        dists = np.random.uniform(0, 5, n).astype(np.float32)

        result = ranker.rank(list(range(n)), query, vecs, dists, 5.0)
        scores = [r.score for r in result]
        assert scores == sorted(scores, reverse=True)
