"""05 - Prompts: Reusable Interaction Templates.

Prompts are user-controlled templates that standardize common
interactions.  Unlike tools (model-controlled) and resources
(app-controlled), prompts are explicitly selected by the user.

Great for:
  - Code review templates
  - Analysis frameworks
  - Multi-step workflows
  - Consistent formatting

Run:
    python examples/05_prompts.py
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Prompt Demo")


# ── Simple prompt ──────────────────────────────────────────────

@mcp.prompt()
def explain_code(code: str, language: str = "python") -> str:
    """Explain a piece of code step by step."""
    return (
        f"Please explain the following {language} code step by step. "
        f"Cover what each section does and any notable patterns:\n\n"
        f"```{language}\n{code}\n```"
    )


# ── Multi-section prompt ──────────────────────────────────────

@mcp.prompt()
def code_review(
    code: str,
    language: str = "python",
    focus: str = "general",
) -> str:
    """Comprehensive code review prompt.

    Args:
        code: The code to review.
        language: Programming language.
        focus: Review focus — general, security, performance, or testing.
    """
    focus_instructions = {
        "general": (
            "Review for:\n"
            "1. Correctness and edge cases\n"
            "2. Code style and readability\n"
            "3. Error handling\n"
            "4. Potential improvements"
        ),
        "security": (
            "Focus your review on security concerns:\n"
            "1. Input validation and sanitization\n"
            "2. Authentication and authorization flaws\n"
            "3. Injection vulnerabilities (SQL, XSS, command)\n"
            "4. Sensitive data exposure\n"
            "5. OWASP Top 10 relevance"
        ),
        "performance": (
            "Focus your review on performance:\n"
            "1. Time and space complexity\n"
            "2. Unnecessary allocations or copies\n"
            "3. Database query efficiency (N+1, missing indexes)\n"
            "4. Caching opportunities\n"
            "5. Concurrency and I/O bottlenecks"
        ),
        "testing": (
            "Focus your review on testability:\n"
            "1. Missing test coverage\n"
            "2. Edge cases not tested\n"
            "3. Mocking and dependency injection\n"
            "4. Test readability and maintenance\n"
            "5. Suggest specific test cases to add"
        ),
    }

    instructions = focus_instructions.get(focus, focus_instructions["general"])

    return (
        f"## Code Review Request\n\n"
        f"**Language:** {language}\n"
        f"**Focus:** {focus}\n\n"
        f"{instructions}\n\n"
        f"### Code\n\n```{language}\n{code}\n```"
    )


# ── Structured analysis prompt ─────────────────────────────────

@mcp.prompt()
def debug_assistant(
    error_message: str,
    code_context: str = "",
    stack_trace: str = "",
) -> str:
    """Help debug an error with structured analysis.

    Args:
        error_message: The error message or description.
        code_context: Relevant code around the error (optional).
        stack_trace: Full stack trace if available (optional).
    """
    parts = [
        "## Debug Assistance Request\n",
        f"**Error:** {error_message}\n",
    ]

    if stack_trace:
        parts.append(f"### Stack Trace\n```\n{stack_trace}\n```\n")

    if code_context:
        parts.append(f"### Code Context\n```\n{code_context}\n```\n")

    parts.append(
        "### Please provide:\n"
        "1. **Root cause** — What is most likely causing this error?\n"
        "2. **Fix** — Specific code changes to resolve it\n"
        "3. **Prevention** — How to prevent similar issues in the future\n"
        "4. **Verification** — How to confirm the fix works"
    )

    return "\n".join(parts)


# ── Architecture decision prompt ───────────────────────────────

@mcp.prompt()
def architecture_decision(
    problem: str,
    constraints: str = "",
    options: str = "",
) -> str:
    """Generate an architecture decision record (ADR) prompt.

    Args:
        problem: The technical problem or decision to evaluate.
        constraints: Known constraints (budget, timeline, team size, etc.).
        options: Comma-separated list of options being considered.
    """
    prompt = (
        "## Architecture Decision Record\n\n"
        f"**Problem Statement:** {problem}\n\n"
    )

    if constraints:
        prompt += f"**Constraints:** {constraints}\n\n"

    if options:
        option_list = [o.strip() for o in options.split(",")]
        prompt += "**Options Under Consideration:**\n"
        for opt in option_list:
            prompt += f"- {opt}\n"
        prompt += "\n"

    prompt += (
        "### Please evaluate:\n"
        "1. **Context** — Relevant technical and business context\n"
        "2. **Options Analysis** — Pros/cons of each option\n"
        "3. **Recommendation** — Which option and why\n"
        "4. **Consequences** — Trade-offs of the recommended approach\n"
        "5. **Migration Path** — Steps to implement the decision"
    )

    return prompt


if __name__ == "__main__":
    mcp.run(transport="stdio")
