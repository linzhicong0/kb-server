import argparse
import asyncio
from contextlib import asynccontextmanager
import logging
import os

from .server import create_server


def main():
    parser = argparse.ArgumentParser(description="KB MCP Server")
    parser.add_argument(
        "--kb-path",
        default=os.environ.get("KB_PATH", "./kb"),
        help="Path to knowledge base directory (default: ./kb, env: KB_PATH)",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default=os.environ.get("KB_TRANSPORT", "stdio"),
        help="Transport mode (default: stdio, env: KB_TRANSPORT)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("KB_PORT", "8080")),
        help="Port for SSE transport (default: 8080, env: KB_PORT)",
    )
    parser.add_argument(
        "--semantic",
        action="store_true",
        default=os.environ.get("KB_SEMANTIC", "").lower() in ("1", "true", "yes"),
        help="Enable semantic search (requires sentence-transformers)",
    )
    parser.add_argument(
        "--semantic-model",
        default=os.environ.get("KB_SEMANTIC_MODEL", "all-MiniLM-L6-v2"),
        help="Sentence-transformers model name (default: all-MiniLM-L6-v2)",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        default=os.environ.get("KB_WATCH", "").lower() in ("1", "true", "yes"),
        help="Watch KB directory for changes and auto-reindex",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    server = create_server(
        kb_path=args.kb_path,
        enable_semantic=args.semantic,
        semantic_model=args.semantic_model,
        watch=args.watch,
    )
    start_watch = getattr(server, "_kb_start_watch", None)
    stop_watch = getattr(server, "_kb_stop_watch", None)

    if args.transport == "sse":
        from mcp.server.sse import SseServerTransport
        from starlette.applications import Starlette
        from starlette.routing import Mount, Route

        sse = SseServerTransport("/messages/")

        async def handle_sse(request):
            async with sse.connect_sse(
                request.scope, request.receive, request._send
            ) as streams:
                await server.run(
                    streams[0], streams[1], server.create_initialization_options()
                )

        @asynccontextmanager
        async def lifespan(_app):
            if start_watch:
                await start_watch()
            try:
                yield
            finally:
                if stop_watch:
                    await stop_watch()

        app = Starlette(
            lifespan=lifespan,
            routes=[
                Route("/sse", endpoint=handle_sse),
                Mount("/messages/", app=sse.handle_post_message),
            ]
        )

        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=args.port)
    else:
        async def run_stdio():
            from mcp.server.stdio import stdio_server

            if start_watch:
                await start_watch()
            try:
                async with stdio_server() as streams:
                    await server.run(
                        streams[0], streams[1], server.create_initialization_options()
                    )
            finally:
                if stop_watch:
                    await stop_watch()

        asyncio.run(run_stdio())


if __name__ == "__main__":
    main()
