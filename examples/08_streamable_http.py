"""08 - Streamable HTTP: Remote MCP Server.

Runs the MCP server over HTTP instead of stdio, enabling:
- Remote connections from any HTTP client
- Multiple simultaneous clients
- Web-based integrations
- Starlette/ASGI mounting

Two modes demonstrated:
  A) Simple — mcp.run(transport="streamable-http")
  B) Mounted — embed MCP inside an existing Starlette/FastAPI app

Run:
    # Mode A: standalone
    python examples/08_streamable_http.py

    # Mode B: mounted in Starlette
    python examples/08_streamable_http.py --mounted

    # Then connect with:
    #   claude mcp add --transport http demo http://localhost:8000/mcp
"""

import argparse
import sys

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("HTTP Demo", host="0.0.0.0", port=8000)


@mcp.tool()
def greet(name: str) -> str:
    """Greet someone by name.

    Args:
        name: The person's name.
    """
    return f"Hello, {name}! (served over HTTP)"


@mcp.tool()
def calculate(expression: str) -> str:
    """Evaluate a simple math expression safely.

    Args:
        expression: A math expression like '2 + 3 * 4'.
    """
    # Only allow safe characters
    allowed = set("0123456789+-*/(). ")
    if not all(c in allowed for c in expression):
        return "Error: expression contains invalid characters"
    try:
        result = eval(expression, {"__builtins__": {}})  # noqa: S307
        return str(result)
    except Exception as e:
        return f"Error: {e}"


@mcp.resource("status://http")
def http_status() -> str:
    """Server status endpoint."""
    return "HTTP MCP server is running"


def run_standalone() -> None:
    """Run as a standalone Streamable HTTP server."""
    print("Starting MCP server on http://0.0.0.0:8000")
    print("Connect with: claude mcp add --transport http demo http://localhost:8000/mcp")
    mcp.run(transport="streamable-http")


def run_mounted() -> None:
    """Mount MCP inside a Starlette app alongside other routes."""
    try:
        import uvicorn
        from starlette.applications import Starlette
        from starlette.responses import JSONResponse
        from starlette.routing import Route
    except ImportError:
        print("Install starlette and uvicorn: pip install starlette uvicorn", file=sys.stderr)
        return

    # Regular HTTP endpoints alongside MCP
    async def health(request):
        return JSONResponse({"status": "healthy", "mcp": True})

    async def info(request):
        return JSONResponse({
            "name": "HTTP Demo",
            "version": "1.0.0",
            "mcp_path": "/mcp",
        })

    app = Starlette(routes=[
        Route("/health", health),
        Route("/info", info),
    ])

    # Mount MCP at /mcp
    mcp.mount_to_starlette(app, path="/mcp")

    print("Starting Starlette + MCP server on http://0.0.0.0:8000")
    print("  MCP endpoint: http://localhost:8000/mcp")
    print("  Health check: http://localhost:8000/health")
    print("  Server info:  http://localhost:8000/info")
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MCP Streamable HTTP server")
    parser.add_argument("--mounted", action="store_true",
                        help="Mount inside a Starlette app")
    args = parser.parse_args()

    if args.mounted:
        run_mounted()
    else:
        run_standalone()
