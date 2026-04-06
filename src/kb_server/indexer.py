"""Markdown knowledge base indexer with frontmatter parsing."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

# Field weights for BM25 — keywords repeated N times to boost relevance
FIELD_WEIGHTS = {
    "keywords": 4,
    "title": 3,
    "description": 2,
    "read_when": 2,
}


@dataclass
class Document:
    """A single knowledge base document."""
    path: str
    title: str
    description: str
    keywords: list[str]
    read_when: str
    content: str
    metadata: dict = field(default_factory=dict)

    @property
    def corpus_text(self) -> str:
        """Build weighted text corpus for BM25 indexing."""
        parts: list[str] = []

        for fname, weight in FIELD_WEIGHTS.items():
            val = getattr(self, fname, "")
            if isinstance(val, list):
                val = " ".join(val)
            if val:
                parts.extend([val] * weight)

        parts.append(self.content)
        return "\n".join(parts)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split markdown into frontmatter dict and body text."""
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", text, re.DOTALL)
    if not match:
        return {}, text
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}, text
    return meta, match.group(2)


def load_document(filepath: str) -> Document | None:
    """Load and parse a single markdown file into a Document."""
    try:
        text = Path(filepath).read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("Failed to read %s: %s", filepath, e)
        return None

    meta, content = parse_frontmatter(text)
    if not meta:
        logger.debug("Skipping %s: no frontmatter", filepath)
        return None

    keywords = meta.get("keywords", [])
    if isinstance(keywords, str):
        keywords = [k.strip() for k in keywords.split(",")]

    return Document(
        path=filepath,
        title=str(meta.get("title", "")),
        description=str(meta.get("description", "")),
        keywords=keywords,
        read_when=str(meta.get("read_when", "")),
        content=content.strip(),
        metadata={k: v for k, v in meta.items()
                  if k not in ("title", "description", "keywords", "read_when")},
    )


class KnowledgeBaseIndexer:
    """Indexes a directory of markdown files."""

    def __init__(self, kb_path: str):
        self.kb_path = Path(kb_path).resolve()
        self.documents: list[Document] = []

    def index(self) -> list[Document]:
        """Scan the KB directory and index all markdown files."""
        self.documents.clear()

        if not self.kb_path.is_dir():
            logger.warning("KB path does not exist: %s", self.kb_path)
            return self.documents

        for root, _dirs, files in os.walk(self.kb_path):
            for fname in files:
                if not fname.endswith((".md", ".markdown")):
                    continue
                fpath = os.path.join(root, fname)
                doc = load_document(fpath)
                if doc:
                    self.documents.append(doc)
                    logger.debug("Indexed: %s", fpath)

        logger.info("Indexed %d documents from %s", len(self.documents), self.kb_path)
        return self.documents

    def get_by_path(self, path: str) -> Document | None:
        """Look up a document by its file path."""
        requested_path = os.path.normpath(path)
        absolute_path = requested_path
        if not os.path.isabs(absolute_path):
            absolute_path = os.path.normpath(str(self.kb_path / requested_path))

        for doc in self.documents:
            doc_path = os.path.normpath(doc.path)
            rel_path = os.path.normpath(os.path.relpath(doc.path, self.kb_path))
            if doc_path == absolute_path or rel_path == requested_path:
                return doc
        return None

    def get_by_title(self, title: str) -> Document | None:
        """Look up a document by its title (exact match, case-insensitive)."""
        title_lower = title.lower()
        for doc in self.documents:
            if doc.title.lower() == title_lower:
                return doc
        return None
