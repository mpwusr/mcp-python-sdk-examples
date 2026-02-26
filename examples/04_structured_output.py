"""04 - Structured Output: Typed Tool Responses.

MCP tools can return structured data validated against JSON schemas.
Supported return types:
  - Pydantic BaseModel
  - TypedDict
  - dataclass
  - dict[str, Any]
  - Primitives (int, float, str, bool — wrapped automatically)

The structured content is sent alongside the text content so both
the model and the client application can consume the result.

Run:
    python examples/04_structured_output.py
"""

from dataclasses import dataclass
from typing import TypedDict

from pydantic import BaseModel, Field

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Structured Output Demo")


# ── 1. Pydantic model ─────────────────────────────────────────

class WeatherData(BaseModel):
    """Structured weather information."""
    city: str
    temperature_f: float = Field(description="Temperature in Fahrenheit")
    humidity: int = Field(description="Humidity percentage 0-100")
    conditions: str
    wind_mph: float = Field(description="Wind speed in mph")


@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Get current weather for a city (simulated).

    Args:
        city: City name to look up weather for.
    """
    # Simulated data — in production this would call a weather API
    mock = {
        "new york": WeatherData(city="New York", temperature_f=72.0, humidity=65, conditions="Partly Cloudy", wind_mph=8.5),
        "london": WeatherData(city="London", temperature_f=59.0, humidity=80, conditions="Overcast", wind_mph=12.0),
        "tokyo": WeatherData(city="Tokyo", temperature_f=78.0, humidity=70, conditions="Sunny", wind_mph=5.0),
    }
    return mock.get(city.lower(), WeatherData(
        city=city, temperature_f=68.0, humidity=50, conditions="Unknown", wind_mph=0.0
    ))


# ── 2. TypedDict ──────────────────────────────────────────────

class ServerMetrics(TypedDict):
    cpu_percent: float
    memory_mb: int
    active_connections: int
    uptime_hours: float


@mcp.tool()
def get_server_metrics() -> ServerMetrics:
    """Get current server performance metrics (simulated)."""
    return {
        "cpu_percent": 42.5,
        "memory_mb": 2048,
        "active_connections": 156,
        "uptime_hours": 720.3,
    }


# ── 3. Dataclass ──────────────────────────────────────────────

@dataclass
class TaskResult:
    """Result of a background task."""
    task_id: str
    status: str
    message: str
    items_processed: int


@mcp.tool()
def run_analysis(dataset: str) -> TaskResult:
    """Run a data analysis task (simulated).

    Args:
        dataset: Name of the dataset to analyse.
    """
    return TaskResult(
        task_id="task-abc123",
        status="completed",
        message=f"Analysis of '{dataset}' finished successfully",
        items_processed=1247,
    )


# ── 4. dict[str, Any] ────────────────────────────────────────

@mcp.tool()
def search_users(query: str, limit: int = 5) -> dict:
    """Search for users by name (simulated).

    Args:
        query: Search query string.
        limit: Maximum number of results.
    """
    fake_users = [
        {"id": 1, "name": "Alice Chen", "email": "alice@example.com"},
        {"id": 2, "name": "Bob Smith", "email": "bob@example.com"},
        {"id": 3, "name": "Carol Davis", "email": "carol@example.com"},
    ]
    matches = [u for u in fake_users if query.lower() in u["name"].lower()]
    return {
        "query": query,
        "total": len(matches),
        "results": matches[:limit],
    }


# ── 5. Primitive (auto-wrapped) ───────────────────────────────

@mcp.tool()
def count_words(text: str) -> int:
    """Count the number of words in a text.

    Args:
        text: The text to count words in.
    """
    return len(text.split())


# ── 6. Nested Pydantic model ─────────────────────────────────

class DailyStats(BaseModel):
    date: str
    views: int
    unique_visitors: int
    bounce_rate: float


class AnalyticsSummary(BaseModel):
    """Website analytics summary."""
    site: str
    period: str
    total_views: int
    days: list[DailyStats]


@mcp.tool()
def get_analytics(site: str, days: int = 3) -> AnalyticsSummary:
    """Get website analytics for the last N days (simulated).

    Args:
        site: Website domain.
        days: Number of days to include.
    """
    daily = [
        DailyStats(date=f"2025-01-{10+i:02d}", views=1200 + i * 100,
                    unique_visitors=800 + i * 50, bounce_rate=0.35 - i * 0.02)
        for i in range(days)
    ]
    return AnalyticsSummary(
        site=site,
        period=f"Last {days} days",
        total_views=sum(d.views for d in daily),
        days=daily,
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
