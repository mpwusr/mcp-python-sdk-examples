"""06 - Lifespan: Server Startup and Shutdown.

The lifespan pattern manages resources that should be initialized
once at startup and cleaned up at shutdown — database connections,
HTTP clients, caches, etc.

The lifespan context is accessible in tools via `ctx.request_context`.

Run:
    python examples/06_lifespan.py
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from mcp.server.fastmcp import Context, FastMCP


# ── Simulated external services ────────────────────────────────

class Database:
    """Simulated async database connection."""

    def __init__(self) -> None:
        self._data: dict[str, str] = {}
        self._connected = False

    async def connect(self) -> None:
        await asyncio.sleep(0.1)  # simulate connection time
        self._connected = True
        # Seed some data
        self._data = {
            "user:1": "Alice",
            "user:2": "Bob",
            "config:theme": "dark",
        }

    async def disconnect(self) -> None:
        await asyncio.sleep(0.05)
        self._connected = False

    async def get(self, key: str) -> str | None:
        if not self._connected:
            raise RuntimeError("Database not connected")
        return self._data.get(key)

    async def set(self, key: str, value: str) -> None:
        if not self._connected:
            raise RuntimeError("Database not connected")
        self._data[key] = value

    async def keys(self, prefix: str = "") -> list[str]:
        return [k for k in self._data if k.startswith(prefix)]


class Cache:
    """Simple in-memory cache."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._store.get(key)

    def set(self, key: str, value: str) -> None:
        self._store[key] = value

    def clear(self) -> None:
        self._store.clear()


# ── Lifespan context ──────────────────────────────────────────

@dataclass
class AppContext:
    """Shared application state available to all tools."""
    db: Database
    cache: Cache
    start_time: float = field(default_factory=lambda: asyncio.get_event_loop().time())


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Initialize shared resources at startup, clean up at shutdown."""
    db = Database()
    cache = Cache()

    # Startup
    await db.connect()
    print("Database connected", flush=True)

    try:
        yield AppContext(db=db, cache=cache)
    finally:
        # Shutdown
        cache.clear()
        await db.disconnect()
        print("Database disconnected", flush=True)


# Pass the lifespan to the server
mcp = FastMCP("Lifespan Demo", lifespan=app_lifespan)


# ── Tools that use lifespan context ───────────────────────────

@mcp.tool()
async def get_value(key: str, ctx: Context) -> str:
    """Look up a value by key, with caching.

    Args:
        key: The key to look up (e.g. 'user:1', 'config:theme').
    """
    app: AppContext = ctx.request_context.lifespan_context

    # Check cache first
    cached = app.cache.get(key)
    if cached is not None:
        await ctx.debug(f"Cache hit for '{key}'")
        return cached

    # Fall back to database
    await ctx.debug(f"Cache miss for '{key}', querying database")
    value = await app.db.get(key)
    if value is None:
        return f"Key '{key}' not found"

    # Populate cache
    app.cache.set(key, value)
    return value


@mcp.tool()
async def set_value(key: str, value: str, ctx: Context) -> str:
    """Store a key-value pair.

    Args:
        key: The key to store.
        value: The value to associate with the key.
    """
    app: AppContext = ctx.request_context.lifespan_context
    await app.db.set(key, value)
    app.cache.set(key, value)
    await ctx.info(f"Stored '{key}' = '{value}'")
    return f"Stored '{key}' successfully"


@mcp.tool()
async def list_keys(prefix: str, ctx: Context) -> list[str]:
    """List all keys matching a prefix.

    Args:
        prefix: Key prefix to filter by (e.g. 'user:' or 'config:').
    """
    app: AppContext = ctx.request_context.lifespan_context
    return await app.db.keys(prefix)


@mcp.tool()
async def server_uptime(ctx: Context) -> str:
    """Get how long the server has been running."""
    app: AppContext = ctx.request_context.lifespan_context
    elapsed = asyncio.get_event_loop().time() - app.start_time
    return f"Server uptime: {elapsed:.1f} seconds"


if __name__ == "__main__":
    mcp.run(transport="stdio")
