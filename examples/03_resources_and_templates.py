"""03 - Resources and Templates: Static and Dynamic Data.

MCP resources expose read-only data to host applications.
Two flavours:
  - Direct resources:   Fixed URI  (e.g. config://app)
  - Resource templates: URI with {params}  (e.g. user://{id}/profile)

The host application decides when to fetch resources — unlike tools,
which the model decides when to call.

Run:
    python examples/03_resources_and_templates.py
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Resource Demo")

# ── In-memory data store ───────────────────────────────────────
USERS = {
    "alice": {"name": "Alice Chen", "role": "engineer", "team": "platform"},
    "bob": {"name": "Bob Smith", "role": "designer", "team": "product"},
    "carol": {"name": "Carol Davis", "role": "manager", "team": "platform"},
}

CONFIG = {
    "app_name": "MCP Demo",
    "version": "1.0.0",
    "debug": False,
    "max_connections": 100,
    "features": ["auth", "logging", "metrics"],
}

DOCS = {
    "getting-started": "# Getting Started\n\nWelcome to the MCP Demo...",
    "api-reference": "# API Reference\n\n## Endpoints\n\n- GET /users ...",
    "changelog": "# Changelog\n\n## v1.0.0\n- Initial release",
}


# ── Direct (static) resources ─────────────────────────────────

@mcp.resource("config://app")
def app_config() -> str:
    """Application configuration as JSON."""
    return json.dumps(CONFIG, indent=2)


@mcp.resource("status://server")
def server_status() -> str:
    """Current server status with timestamp."""
    return json.dumps({
        "status": "healthy",
        "uptime_check": datetime.now(timezone.utc).isoformat(),
        "user_count": len(USERS),
    }, indent=2)


@mcp.resource("data://users")
def all_users() -> str:
    """List all users as JSON."""
    return json.dumps(list(USERS.values()), indent=2)


# ── Resource templates (dynamic) ──────────────────────────────

@mcp.resource("user://{user_id}/profile")
def user_profile(user_id: str) -> str:
    """Fetch a single user profile by ID.

    Args:
        user_id: The user's unique identifier (e.g. alice, bob).
    """
    user = USERS.get(user_id)
    if not user:
        return json.dumps({"error": f"User '{user_id}' not found"})
    return json.dumps(user, indent=2)


@mcp.resource("user://{user_id}/teammates")
def user_teammates(user_id: str) -> str:
    """Find teammates of a given user.

    Args:
        user_id: The user's unique identifier.
    """
    user = USERS.get(user_id)
    if not user:
        return json.dumps({"error": f"User '{user_id}' not found"})

    teammates = [
        u for uid, u in USERS.items()
        if u["team"] == user["team"] and uid != user_id
    ]
    return json.dumps(teammates, indent=2)


@mcp.resource("docs://{slug}")
def documentation(slug: str) -> str:
    """Fetch a documentation page by slug.

    Args:
        slug: Document identifier (getting-started, api-reference, changelog).
    """
    doc = DOCS.get(slug)
    if not doc:
        available = ", ".join(DOCS.keys())
        return f"Document '{slug}' not found. Available: {available}"
    return doc


# ── File-based resource ───────────────────────────────────────

@mcp.resource("file://readme")
def readme_file() -> str:
    """Contents of the project README (if present)."""
    readme = Path(__file__).parent.parent / "README.md"
    if readme.exists():
        return readme.read_text()
    return "README.md not found."


if __name__ == "__main__":
    mcp.run(transport="stdio")
