"""Optional semantic search using sentence-transformers."""

from __future__ import annotations

import logging

from .indexer import Document
from .search import SearchResult

logger = logging.getLogger(__name__)


class SemanticSearchEngine:
    """Semantic search using sentence-transformers embeddings + cosine similarity."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._embeddings = None
        self._doc_texts: list[str] = []
        self._documents: list[Document] = []

    def _get_model(self):
        """Lazy-load the sentence-transformers model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError:
                raise RuntimeError(
                    "sentence-transformers is not installed. "
                    "Install with: pip install kb-server[semantic]"
                )
            logger.info("Loading semantic model: %s", self.model_name)
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def index(self, documents: list[Document]) -> None:
        """Build semantic embeddings from documents."""
        if not documents:
            self._documents = []
            self._doc_texts = []
            self._embeddings = None
            logger.info("Semantic index cleared; no documents available")
            return

        model = self._get_model()
        self._documents = documents
        self._doc_texts = [
            f"{doc.title}\n{doc.description}\n{' '.join(doc.keywords)}\n{doc.read_when}\n{doc.content}"
            for doc in documents
        ]
        logger.info("Computing embeddings for %d documents...", len(documents))
        self._embeddings = model.encode(self._doc_texts, normalize_embeddings=True)
        logger.info("Semantic index built with %d documents", len(documents))

    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        """Semantic search returning top_k results."""
        if self._embeddings is None or not self._documents:
            return []

        import numpy as np

        model = self._get_model()
        query_embedding = model.encode([query], normalize_embeddings=True)

        similarities = np.dot(self._embeddings, query_embedding.T).flatten()
        top_indices = similarities.argsort()[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score > 0.1:  # minimum similarity threshold
                results.append(SearchResult(
                    document=self._documents[idx],
                    score=0.0,
                    semantic_score=score,
                ))
        return results


class HybridSearchEngine:
    """Combine BM25 and semantic search with configurable weighting."""

    def __init__(self, bm25_engine, semantic_engine, semantic_weight: float = 0.4):
        self.bm25_engine = bm25_engine
        self.semantic_engine = semantic_engine
        self.semantic_weight = semantic_weight  # 0.0 = pure BM25, 1.0 = pure semantic

    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        """Hybrid search combining BM25 and semantic scores."""
        bm25_results = self.bm25_engine.search(query, top_k=top_k * 3)
        semantic_results = self.semantic_engine.search(query, top_k=top_k * 3)

        # Normalize BM25 scores to [0, 1]
        bm25_map: dict[str, SearchResult] = {}
        max_bm25 = max((r.score for r in bm25_results), default=1.0) or 1.0
        for r in bm25_results:
            r.score = r.score / max_bm25
            bm25_map[r.document.path] = r

        # Build combined scores
        combined: dict[str, SearchResult] = {}

        for r in bm25_results:
            bm25_score = r.score * (1 - self.semantic_weight)
            combined[r.document.path] = SearchResult(
                document=r.document,
                score=bm25_score,
            )

        for r in semantic_results:
            sem_score = (r.semantic_score or 0) * self.semantic_weight
            if r.document.path in combined:
                combined[r.document.path].score += sem_score
                combined[r.document.path].semantic_score = r.semantic_score
            else:
                combined[r.document.path] = SearchResult(
                    document=r.document,
                    score=sem_score,
                    semantic_score=r.semantic_score,
                )

        results = sorted(combined.values(), key=lambda r: r.score, reverse=True)
        return results[:top_k]
