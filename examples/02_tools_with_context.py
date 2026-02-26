"""02 - Tools with Context: Logging, Progress, and Async.

Demonstrates using the Context object inside tools for:
- Logging messages at different levels (debug, info, warning, error)
- Reporting progress on long-running operations
- Async tool execution

The Context is injected automatically when you add a `ctx: Context`
parameter to any tool function.

Run:
    python examples/02_tools_with_context.py
"""

import asyncio

from mcp.server.fastmcp import Context, FastMCP

mcp = FastMCP("Context Demo")


@mcp.tool()
async def process_data(items: list[str], ctx: Context) -> str:
    """Process a list of items with progress reporting and logging.

    Args:
        items: List of strings to process.
    """
    total = len(items)
    if total == 0:
        await ctx.warning("Received empty item list")
        return "No items to process."

    await ctx.info(f"Starting to process {total} items")
    results = []

    for i, item in enumerate(items):
        # Report progress so the client can show a progress bar
        await ctx.report_progress(progress=i, total=total)
        await ctx.debug(f"Processing item {i + 1}/{total}: {item}")

        # Simulate work
        await asyncio.sleep(0.5)
        results.append(item.upper())

    await ctx.report_progress(progress=total, total=total)
    await ctx.info(f"Finished processing {total} items")

    return ", ".join(results)


@mcp.tool()
async def fetch_with_retry(url: str, max_retries: int, ctx: Context) -> str:
    """Simulate fetching a URL with retry logic and status logging.

    Args:
        url: The URL to fetch.
        max_retries: Maximum number of retry attempts.
    """
    for attempt in range(1, max_retries + 1):
        await ctx.report_progress(progress=attempt, total=max_retries)
        await ctx.info(f"Attempt {attempt}/{max_retries} for {url}")

        # Simulate intermittent failures
        if attempt < max_retries:
            await ctx.warning(f"Attempt {attempt} failed, retrying...")
            await asyncio.sleep(1)
        else:
            await ctx.info("Request succeeded")
            return f"Successfully fetched content from {url}"

    return "All retries exhausted"


@mcp.tool()
async def multi_step_pipeline(text: str, ctx: Context) -> str:
    """Run a multi-step text processing pipeline with progress.

    Args:
        text: Input text to process through the pipeline.
    """
    steps = [
        ("Tokenizing", lambda t: t.split()),
        ("Filtering", lambda tokens: [t for t in tokens if len(t) > 2]),
        ("Normalizing", lambda tokens: [t.lower() for t in tokens]),
        ("Joining", lambda tokens: " ".join(tokens)),
    ]

    result = text
    for i, (name, fn) in enumerate(steps):
        await ctx.report_progress(progress=i, total=len(steps))
        await ctx.info(f"Step {i + 1}/{len(steps)}: {name}")
        result = fn(result)
        await asyncio.sleep(0.3)

    await ctx.report_progress(progress=len(steps), total=len(steps))
    return result


if __name__ == "__main__":
    mcp.run(transport="stdio")
