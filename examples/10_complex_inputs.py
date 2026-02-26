"""10 - Complex Inputs: Pydantic Validation for Tool Parameters.

MCP tools can accept complex, nested input types validated by
Pydantic.  This enables:
- Nested objects and lists
- Field constraints (max_length, ge, le, regex)
- Custom validation logic
- Self-documenting parameter schemas

The JSON Schema is generated automatically from the type hints
and sent to the LLM so it knows the expected structure.

Run:
    python examples/10_complex_inputs.py
"""

from typing import Annotated

from pydantic import BaseModel, Field, field_validator

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Complex Inputs Demo")


# ── Nested models ──────────────────────────────────────────────

class Address(BaseModel):
    street: str = Field(max_length=200)
    city: str = Field(max_length=100)
    state: str = Field(max_length=50)
    zip_code: str = Field(pattern=r"^\d{5}(-\d{4})?$")
    country: str = Field(default="US", max_length=2)


class ContactInfo(BaseModel):
    email: str = Field(pattern=r"^[\w.-]+@[\w.-]+\.\w+$")
    phone: str = Field(default="", max_length=20)
    address: Address


class Employee(BaseModel):
    name: str = Field(max_length=100)
    title: str = Field(max_length=100)
    department: str
    contact: ContactInfo
    skills: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("department")
    @classmethod
    def validate_department(cls, v: str) -> str:
        allowed = {"engineering", "product", "design", "marketing", "sales", "hr"}
        if v.lower() not in allowed:
            raise ValueError(f"Department must be one of: {', '.join(sorted(allowed))}")
        return v.lower()


@mcp.tool()
def register_employee(employee: Employee) -> str:
    """Register a new employee in the system.

    Validates all fields including nested address, email format,
    and department membership.

    Args:
        employee: Full employee record with contact information.
    """
    return (
        f"Registered {employee.name} ({employee.title}) in {employee.department}. "
        f"Email: {employee.contact.email}, "
        f"Location: {employee.contact.address.city}, {employee.contact.address.state}. "
        f"Skills: {', '.join(employee.skills) if employee.skills else 'none listed'}."
    )


# ── Constrained list inputs ───────────────────────────────────

class ScoreEntry(BaseModel):
    student: str = Field(max_length=50)
    score: float = Field(ge=0, le=100, description="Score from 0 to 100")
    subject: str


@mcp.tool()
def compute_grades(
    entries: list[ScoreEntry],
    curve: Annotated[float, Field(ge=0, le=20, description="Curve points to add")] = 0,
) -> str:
    """Compute letter grades for a list of student scores.

    Args:
        entries: List of student score entries.
        curve: Optional curve points to add to each score (0-20).
    """
    results = []
    for e in entries:
        adjusted = min(e.score + curve, 100)
        if adjusted >= 90:
            grade = "A"
        elif adjusted >= 80:
            grade = "B"
        elif adjusted >= 70:
            grade = "C"
        elif adjusted >= 60:
            grade = "D"
        else:
            grade = "F"
        results.append(f"  {e.student} ({e.subject}): {e.score} + {curve} curve = {adjusted:.1f} -> {grade}")

    return "Grade Report:\n" + "\n".join(results)


# ── Configuration object ──────────────────────────────────────

class RetryConfig(BaseModel):
    max_retries: int = Field(ge=1, le=10, default=3)
    backoff_seconds: float = Field(ge=0.1, le=60.0, default=1.0)
    timeout_seconds: float = Field(ge=1.0, le=300.0, default=30.0)


class ApiConfig(BaseModel):
    base_url: str = Field(pattern=r"^https?://")
    api_version: str = Field(default="v1", pattern=r"^v\d+$")
    retry: RetryConfig = Field(default_factory=RetryConfig)
    headers: dict[str, str] = Field(default_factory=dict)


@mcp.tool()
def test_api_config(config: ApiConfig) -> str:
    """Validate and summarize an API configuration.

    Args:
        config: API client configuration with retry settings.
    """
    return (
        f"API Configuration Summary:\n"
        f"  Endpoint: {config.base_url}/{config.api_version}\n"
        f"  Retry: up to {config.retry.max_retries}x, "
        f"{config.retry.backoff_seconds}s backoff, "
        f"{config.retry.timeout_seconds}s timeout\n"
        f"  Custom headers: {len(config.headers)}"
    )


# ── Tagged union pattern ──────────────────────────────────────

class TextBlock(BaseModel):
    type: str = Field(default="text", pattern="^text$")
    content: str


class ImageBlock(BaseModel):
    type: str = Field(default="image", pattern="^image$")
    url: str = Field(pattern=r"^https?://")
    alt_text: str = Field(default="", max_length=200)


class Document(BaseModel):
    title: str = Field(max_length=200)
    author: str = Field(max_length=100)
    blocks: list[TextBlock | ImageBlock] = Field(min_length=1)


@mcp.tool()
def analyze_document(doc: Document) -> str:
    """Analyze a structured document with mixed content blocks.

    Args:
        doc: Document with text and image blocks.
    """
    text_count = sum(1 for b in doc.blocks if isinstance(b, TextBlock))
    image_count = sum(1 for b in doc.blocks if isinstance(b, ImageBlock))
    total_chars = sum(len(b.content) for b in doc.blocks if isinstance(b, TextBlock))

    return (
        f"Document: '{doc.title}' by {doc.author}\n"
        f"  Blocks: {len(doc.blocks)} ({text_count} text, {image_count} image)\n"
        f"  Total text length: {total_chars} characters"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
