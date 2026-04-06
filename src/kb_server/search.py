"""BM25 search engine for knowledge base documents."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from .indexer import Document

logger = logging.getLogger(__name__)


def tokenize(text: str) -> list[str]:
    """Simple tokenizer: lowercase, split on non-alphanumeric, filter empties."""
    return [tok for tok in re.split(r"\W+", text.lower()) if tok]


@dataclass
class SearchResult:
    """A single search result."""
    document: Document
    score: float
    semantic_score: float | None = None


class BM25SearchEngine:
    """BM25-based search over indexed documents."""

    def __init__(self):
        self.documents: list[Document] = []
        self.bm25: BM25Okapi | None = None
        self.corpus: list[list[str]] = []

    def index(self, documents: list[Document]) -> None:
        """Build the BM25 index from documents."""
        self.documents = documents
        self.corpus = [tokenize(doc.corpus_text) for doc in documents]
        if not self.corpus:
            self.bm25 = None
            logger.info("BM25 index cleared; no documents available")
            return
        self.bm25 = BM25Okapi(self.corpus)
        logger.info("BM25 index built with %d documents", len(documents))

    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        """Search the index, return top_k results."""
        if not self.bm25 or not self.documents:
            return []

        tokenized_query = tokenize(query)
        if not tokenized_query:
            return []

        scores = self.bm25.get_scores(tokenized_query)

        results = [
            SearchResult(document=doc, score=float(score))
            for doc, score in zip(self.documents, scores)
            if score > 0
        ]
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]
