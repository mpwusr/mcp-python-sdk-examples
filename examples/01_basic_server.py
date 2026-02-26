"""01 - Basic MCP Server: Tools, Resources, and Prompts.

The simplest possible MCP server exposing all three primitives:
- Tool:     Executable function the model can call
- Resource: Read-only data the application can fetch
- Prompt:   Reusable template the user can invoke

Run:
    # Stdio transport (local)
    python examples/01_basic_server.py

    # Or with the MCP Inspector for debugging
    mcp dev examples/01_basic_server.py
"""

from mcp.server.fastmcp import FastMCP

# Create the server with a human-readable name
mcp = FastMCP("Demo Server")


# ── Tools ──────────────────────────────────────────────────────
# Tools are functions the model can call.  Type hints become the
# JSON Schema that describes parameters to the LLM.

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b


@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@mcp.tool()
def reverse_string(text: str) -> str:
    """Reverse a string."""
    return text[::-1]


# ── Resources ──────────────────────────────────────────────────
# Resources are read-only data the host application can retrieve.
# They use URI patterns — fixed URIs for static data, templates
# with {parameters} for dynamic data.

@mcp.resource("info://about")
def about() -> str:
    """Static resource: server description."""
    return "This is a demo MCP server showing tools, resources, and prompts."


@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    """Template resource: personalized greeting."""
    return f"Hello, {name}! Welcome to MCP."


# ── Prompts ────────────────────────────────────────────────────
# Prompts are reusable templates the user selects explicitly.
# They're great for standardizing common interactions.

@mcp.prompt()
def code_review(code: str, language: str = "python") -> str:
    """Generate a code review prompt."""
    return (
        f"Please review the following {language} code for bugs, "
        f"style issues, and potential improvements:\n\n```{language}\n{code}\n```"
    )


@mcp.prompt()
def summarize(text: str, style: str = "concise") -> str:
    """Generate a summarization prompt."""
    styles = {
        "concise": "Provide a brief 2-3 sentence summary",
        "detailed": "Provide a comprehensive paragraph summary",
        "bullet": "Summarize as a bullet-point list",
    }
    instruction = styles.get(style, styles["concise"])
    return f"{instruction} of the following text:\n\n{text}"


# ── Run ────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Default: stdio transport (works with Claude Desktop, Claude Code)
    mcp.run(transport="stdio")
