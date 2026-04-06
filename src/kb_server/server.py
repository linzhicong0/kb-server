"""MCP server for knowledge base retrieval."""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

from mcp.server import Server
from mcp.server import NotificationOptions
from mcp.server.models import InitializationOptions
from mcp.types import (
    Tool,
    TextContent,
)

from .indexer import KnowledgeBaseIndexer
from .search import BM25SearchEngine, SearchResult
from .semantic import SemanticSearchEngine, HybridSearchEngine

logger = logging.getLogger(__name__)


def _format_result(result: SearchResult, include_content: bool = True) -> str:
    """Format a search result for MCP output."""
    doc = result.document
    lines = [
        f"## {doc.title or Path(doc.path).stem}",
        f"- **Path**: {doc.path}",
    ]
    if doc.description:
        lines.append(f"- **Description**: {doc.description}")
    if doc.keywords:
        lines.append(f"- **Keywords**: {', '.join(doc.keywords)}")
    if doc.read_when:
        lines.append(f"- **Read When**: {doc.read_when}")
    lines.append(f"- **BM25 Score**: {result.score:.4f}")
    if result.semantic_score is not None:
        lines.append(f"- **Semantic Score**: {result.semantic_score:.4f}")

    if include_content:
        lines.append("")
        lines.append(doc.content)

    return "\n".join(lines)


def create_server(
    kb_path: str,
    enable_semantic: bool = False,
    semantic_model: str = "all-MiniLM-L6-v2",
    watch: bool = False,
) -> Server:
    """Create and configure the MCP server."""
    server = Server("kb-server")
    indexer = KnowledgeBaseIndexer(kb_path)
    bm25_engine = BM25SearchEngine()
    semantic_engine = SemanticSearchEngine(semantic_model) if enable_semantic else None
    hybrid_engine: HybridSearchEngine | None = None

    def _do_index():
        nonlocal hybrid_engine
        docs = indexer.index()
        bm25_engine.index(docs)
        if semantic_engine:
            semantic_engine.index(docs)
            hybrid_engine = HybridSearchEngine(bm25_engine, semantic_engine)

    _do_index()

    if watch:
        watch_task: asyncio.Task | None = None

        async def _watch_loop():
            last_mtime = _get_latest_mtime()
            while True:
                await asyncio.sleep(5)
                current_mtime = _get_latest_mtime()
                if current_mtime > last_mtime:
                    logger.info("KB change detected, reindexing...")
                    _do_index()
                    last_mtime = current_mtime

        def _get_latest_mtime() -> float:
            latest = 0.0
            kb = Path(kb_path).resolve()
            if kb.is_dir():
                for f in kb.rglob("*.md*"):
                    try:
                        latest = max(latest, f.stat().st_mtime)
                    except OSError:
                        pass
            return latest

        async def _start_watch_task() -> None:
            nonlocal watch_task
            if watch_task and not watch_task.done():
                return
            watch_task = asyncio.create_task(_watch_loop())
            server._kb_watch_task = watch_task

        async def _stop_watch_task() -> None:
            nonlocal watch_task
            if not watch_task:
                return
            watch_task.cancel()
            try:
                await watch_task
            except asyncio.CancelledError:
                pass
            watch_task = None
            server._kb_watch_task = None

        server._kb_start_watch = _start_watch_task
        server._kb_stop_watch = _stop_watch_task

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name="search_knowledge",
                description="Search the knowledge base using BM25 (and optional semantic search). "
                            "Returns matching documents ranked by relevance.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query",
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Number of results to return (default: 5)",
                            "default": 5,
                        },
                        "include_content": {
                            "type": "boolean",
                            "description": "Include full document content in results (default: true)",
                            "default": True,
                        },
                    },
                    "required": ["query"],
                },
            ),
            Tool(
                name="read_knowledge",
                description="Read a specific knowledge base document by its file path or title.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "File path of the document",
                        },
                        "title": {
                            "type": "string",
                            "description": "Title of the document (alternative to path)",
                        },
                    },
                },
            ),
            Tool(
                name="list_knowledge",
                description="List all documents in the knowledge base with their metadata.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "Filter by keyword (optional)",
                        },
                    },
                },
            ),
            Tool(
                name="reindex_knowledge",
                description="Force reindex the knowledge base directory. Use after adding or modifying files.",
                inputSchema={
                    "type": "object",
                    "properties": {},
                },
            ),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        if name == "search_knowledge":
            query = arguments["query"]
            top_k = arguments.get("top_k", 5)
            include_content = arguments.get("include_content", True)

            if hybrid_engine:
                results = hybrid_engine.search(query, top_k=top_k)
            else:
                results = bm25_engine.search(query, top_k=top_k)

            if not results:
                return [TextContent(
                    type="text",
                    text=f"No results found for: {query}",
                )]

            output_parts = [f"Found {len(results)} result(s) for: **{query}**\n"]
            for i, result in enumerate(results, 1):
                output_parts.append(f"### Result {i}")
                output_parts.append(_format_result(result, include_content))
                output_parts.append("---")

            return [TextContent(type="text", text="\n".join(output_parts))]

        elif name == "read_knowledge":
            path = arguments.get("path")
            title = arguments.get("title")

            if path:
                doc = indexer.get_by_path(path)
            elif title:
                doc = indexer.get_by_title(title)
            else:
                return [TextContent(
                    type="text",
                    text="Please provide either 'path' or 'title'.",
                )]

            if not doc:
                return [TextContent(
                    type="text",
                    text=f"Document not found. Available: {len(indexer.documents)} documents indexed.",
                )]

            result = SearchResult(document=doc, score=1.0)
            return [TextContent(
                type="text",
                text=_format_result(result, include_content=True),
            )]

        elif name == "list_knowledge":
            keyword_filter = arguments.get("keyword", "").lower()
            docs = indexer.documents

            if keyword_filter:
                docs = [
                    d for d in docs
                    if any(keyword_filter in kw.lower() for kw in d.keywords)
                ]

            if not docs:
                return [TextContent(
                    type="text",
                    text="No documents found." if not keyword_filter
                    else f"No documents with keyword: {keyword_filter}",
                )]

            lines = [f"**{len(docs)} document(s)** in knowledge base:\n"]
            for doc in docs:
                rel_path = os.path.relpath(doc.path, indexer.kb_path)
                line = f"- **{doc.title or rel_path}** ({rel_path})"
                if doc.keywords:
                    line += f" `{'` `'.join(doc.keywords)}`"
                if doc.description:
                    line += f"\n  {doc.description}"
                lines.append(line)

            return [TextContent(type="text", text="\n".join(lines))]

        elif name == "reindex_knowledge":
            _do_index()
            return [TextContent(
                type="text",
                text=f"Reindexed: {len(indexer.documents)} documents.",
            )]

        return [TextContent(type="text", text=f"Unknown tool: {name}")]

    return server
