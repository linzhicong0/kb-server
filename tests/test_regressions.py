from pathlib import Path

import pytest

from kb_server.indexer import KnowledgeBaseIndexer
from kb_server.search import BM25SearchEngine
from kb_server.server import create_server


def write_document(path: Path, title: str = "Guide") -> None:
    path.write_text(
        """---
title: Guide
description: Test document
keywords:
  - testing
read_when: When validating the knowledge base server
---

This is a test document.
""".replace("Guide", title, 1),
        encoding="utf-8",
    )


def test_bm25_empty_index_returns_no_results() -> None:
    engine = BM25SearchEngine()

    engine.index([])

    assert engine.search("anything") == []


def test_create_server_with_empty_kb_does_not_crash(tmp_path: Path) -> None:
    server = create_server(str(tmp_path))

    assert server is not None


def test_get_by_path_accepts_relative_and_absolute_paths(tmp_path: Path) -> None:
    kb_path = tmp_path / "kb"
    kb_path.mkdir()
    document_path = kb_path / "guide.md"
    write_document(document_path)

    indexer = KnowledgeBaseIndexer(str(kb_path))
    indexer.index()

    assert indexer.get_by_path("guide.md") is not None
    assert indexer.get_by_path("./guide.md") is not None
    assert indexer.get_by_path(str(document_path)) is not None


@pytest.mark.asyncio
async def test_watch_task_starts_and_stops_on_running_loop(tmp_path: Path) -> None:
    kb_path = tmp_path / "kb"
    kb_path.mkdir()
    write_document(kb_path / "guide.md")

    server = create_server(str(kb_path), watch=True)

    assert hasattr(server, "_kb_start_watch")
    assert getattr(server, "_kb_watch_task", None) is None

    await server._kb_start_watch()
    task = server._kb_watch_task

    assert task is not None
    assert task.get_loop().is_running()

    await server._kb_stop_watch()

    assert getattr(server, "_kb_watch_task", None) is None