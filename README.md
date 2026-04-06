# KB Server — MCP Knowledge Base Retrieval

An MCP (Model Context Protocol) server for knowledge base retrieval using BM25 search, with optional semantic search support.

## Features

- **BM25 Search** — Fast keyword-based retrieval using BM25Okapi
- **Frontmatter-driven** — Uses `title`, `description`, `keywords`, and `read_when` from markdown frontmatter
- **Optional Semantic Search** — Sentence-transformers embeddings for hybrid BM25 + semantic ranking
- **Multiple Transports** — stdio and SSE (HTTP) support
- **File Watching** — Auto-reindex when knowledge base files change

## Knowledge Base Format

Each markdown file should have frontmatter with these fields:

```markdown
---
title: "Document Title"
description: "Brief description of the document"
keywords:
  - keyword1
  - keyword2
  - keyword3
read_when: "When this knowledge should be applied"
---

Document content goes here...
```

## Installation

```bash
# Basic install (BM25 only)
pip install -e .

# With semantic search support
pip install -e ".[semantic]"
```

## Usage

### CLI

```bash
# stdio transport (default, for Claude Code / Claude Desktop)
kb-server --kb-path ./kb

# SSE transport (HTTP)
kb-server --kb-path ./kb --transport sse --port 8080

# With semantic search enabled
kb-server --kb-path ./kb --semantic --semantic-model all-MiniLM-L6-v2

# With file watching (auto-reindex on changes)
kb-server --kb-path ./kb --watch

# Verbose logging
kb-server --kb-path ./kb -v
```

### Environment Variables

| Variable            | Default            | Description                      |
| ------------------- | ------------------ | -------------------------------- |
| `KB_PATH`           | `./kb`             | Path to knowledge base directory |
| `KB_TRANSPORT`      | `stdio`            | Transport mode (stdio, sse)      |
| `KB_PORT`           | `8080`             | Port for SSE transport           |
| `KB_SEMANTIC`       | `false`            | Enable semantic search           |
| `KB_SEMANTIC_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model      |
| `KB_WATCH`          | `false`            | Watch for file changes           |

### Claude Desktop Configuration

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "kb": {
      "command": "kb-server",
      "args": ["--kb-path", "/path/to/your/kb"]
    }
  }
}
```

### Claude Code Configuration

Add to your `.mcp.json`:

```json
{
  "mcpServers": {
    "kb": {
      "command": "kb-server",
      "args": ["--kb-path", "./kb"]
    }
  }
}
```

## MCP Tools

| Tool                | Description                                                                                       |
| ------------------- | ------------------------------------------------------------------------------------------------- |
| `search_knowledge`  | Search the KB using BM25 (+ optional semantic). Params: `query`, `top_k`, `include_content`       |
| `read_knowledge`    | Read a specific document by `path` or `title`. `path` may be relative to the KB root or absolute. |
| `list_knowledge`    | List all documents, optionally filter by `keyword`                                                |
| `reindex_knowledge` | Force reindex the knowledge base                                                                  |

## How BM25 Scoring Works

Documents are indexed with weighted fields:

| Field         | Weight | Purpose                                  |
| ------------- | ------ | ---------------------------------------- |
| `keywords`    | 4x     | Strongest signal — exact keyword matches |
| `title`       | 3x     | High priority — document title           |
| `description` | 2x     | Medium — document summary                |
| `read_when`   | 2x     | Medium — context matching                |
| content       | 1x     | Standard — full text body                |

When semantic search is enabled, scores are combined: 60% BM25 + 40% semantic similarity.
