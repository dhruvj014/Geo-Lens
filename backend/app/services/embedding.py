import numpy as np
from sentence_transformers import SentenceTransformer
from app.config import get_settings

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        settings = get_settings()
        _model = SentenceTransformer(settings.embedding_model)
    return _model


class EmbeddingService:
    """Generates sentence embeddings using sentence-transformers.

    The model is loaded once and reused. Embeddings are L2-normalized
    so cosine similarity reduces to a dot product.
    """

    def __init__(self):
        self.model = _get_model()
        self.dim = get_settings().embedding_dim

    def encode(self, text: str) -> np.ndarray:
        vec = self.model.encode(text, normalize_embeddings=True)
        return vec.astype(np.float32)

    def encode_batch(self, texts: list[str], batch_size: int = 256) -> np.ndarray:
        vecs = self.model.encode(texts, normalize_embeddings=True, batch_size=batch_size, show_progress_bar=len(texts) > 100)
        return vecs.astype(np.float32)

    def cosine_similarity(self, query_vec: np.ndarray, candidate_vecs: np.ndarray) -> np.ndarray:
        """Compute cosine similarity between a query and multiple candidates.

        Since embeddings are L2-normalized, this is just a dot product.
        """
        return candidate_vecs @ query_vec
