import numpy as np
import pytest
from app.services.embedding import EmbeddingService


@pytest.fixture(scope="module")
def emb():
    return EmbeddingService()


class TestEmbeddingService:
    def test_encode_returns_correct_shape(self, emb):
        vec = emb.encode("cozy coffee shop")
        assert vec.shape == (384,)
        assert vec.dtype == np.float32

    def test_embeddings_are_normalized(self, emb):
        vec = emb.encode("Italian restaurant downtown")
        norm = np.linalg.norm(vec)
        assert abs(norm - 1.0) < 1e-5

    def test_similar_texts_have_high_similarity(self, emb):
        v1 = emb.encode("coffee shop with good espresso")
        v2 = emb.encode("cafe with great coffee drinks")
        v3 = emb.encode("auto repair shop for car maintenance")

        sim_close = float(v1 @ v2)
        sim_far = float(v1 @ v3)
        assert sim_close > sim_far

    def test_batch_encode(self, emb):
        texts = ["park with trails", "downtown bar", "quiet library"]
        vecs = emb.encode_batch(texts)
        assert vecs.shape == (3, 384)
        for v in vecs:
            assert abs(np.linalg.norm(v) - 1.0) < 1e-5

    def test_cosine_similarity(self, emb):
        query = emb.encode("romantic restaurant")
        candidates = emb.encode_batch([
            "fine dining for date night",
            "hardware store tools",
        ])
        sims = emb.cosine_similarity(query, candidates)
        assert sims.shape == (2,)
        assert sims[0] > sims[1]
