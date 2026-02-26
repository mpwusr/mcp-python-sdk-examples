"""09 - Images: Returning Visual Content from Tools.

MCP tools can return images alongside text.  The FastMCP Image
helper handles encoding and MIME type automatically.

This example shows:
- Generating images with Pillow
- Returning them via the Image helper
- Combining text and image responses

Run:
    python examples/09_images.py

Requires:
    pip install Pillow
"""

import io
import math

from PIL import Image as PILImage, ImageDraw, ImageFont

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.utilities.types import Image

mcp = FastMCP("Image Demo")


@mcp.tool()
def create_color_swatch(hex_color: str, size: int = 200) -> Image:
    """Create a solid color swatch image.

    Args:
        hex_color: Hex color code (e.g. '#FF6B6B' or 'FF6B6B').
        size: Width and height in pixels.
    """
    color = hex_color.lstrip("#")
    if len(color) != 6:
        # Return a red error swatch
        color = "FF0000"

    img = PILImage.new("RGB", (size, size), f"#{color}")

    # Add the color code as text
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size=size // 8)
    except (OSError, IOError):
        font = ImageFont.load_default()

    text = f"#{color.upper()}"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (size - text_w) // 2
    y = size - text_h - size // 10

    # Contrast text color
    r, g, b = int(color[:2], 16), int(color[2:4], 16), int(color[4:6], 16)
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    text_color = "black" if brightness > 128 else "white"
    draw.text((x, y), text, fill=text_color, font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


@mcp.tool()
def create_chart(values: list[float], title: str = "Chart") -> Image:
    """Create a simple bar chart image.

    Args:
        values: List of numeric values to chart.
        title: Chart title.
    """
    width, height = 600, 400
    margin = 60
    bar_gap = 10

    img = PILImage.new("RGB", (width, height), "#1A1A2E")
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size=16)
        title_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size=20)
    except (OSError, IOError):
        font = ImageFont.load_default()
        title_font = font

    # Title
    draw.text((width // 2 - len(title) * 5, 10), title, fill="white", font=title_font)

    if not values:
        draw.text((width // 2 - 40, height // 2), "No data", fill="gray", font=font)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return Image(data=buf.getvalue(), format="png")

    max_val = max(abs(v) for v in values) or 1
    chart_h = height - 2 * margin
    chart_w = width - 2 * margin
    bar_w = (chart_w - bar_gap * (len(values) - 1)) // len(values)

    colors = ["#00BFA5", "#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF"]

    for i, val in enumerate(values):
        bar_h = int((val / max_val) * chart_h * 0.9)
        x = margin + i * (bar_w + bar_gap)
        y = margin + chart_h - bar_h if bar_h > 0 else margin + chart_h
        color = colors[i % len(colors)]
        draw.rectangle([x, y, x + bar_w, margin + chart_h], fill=color)
        # Value label
        draw.text((x + bar_w // 4, y - 20), str(round(val, 1)), fill="white", font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


@mcp.tool()
def create_gradient(
    color1: str,
    color2: str,
    width: int = 400,
    height: int = 100,
) -> Image:
    """Create a horizontal gradient between two colors.

    Args:
        color1: Start color hex code.
        color2: End color hex code.
        width: Image width in pixels.
        height: Image height in pixels.
    """
    c1 = tuple(int(color1.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    c2 = tuple(int(color2.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))

    img = PILImage.new("RGB", (width, height))
    for x in range(width):
        ratio = x / (width - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        for y in range(height):
            img.putpixel((x, y), (r, g, b))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


if __name__ == "__main__":
    mcp.run(transport="stdio")
