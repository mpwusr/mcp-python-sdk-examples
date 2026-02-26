"""07 - Stdio Client: Connecting to an MCP Server.

Demonstrates a client that:
1. Spawns a server as a subprocess via stdio transport
2. Lists available tools, resources, and prompts
3. Calls tools and reads resources
4. Integrates with the Anthropic API for a tool-use loop

Run:
    # Basic discovery (no API key needed)
    python examples/07_stdio_client.py

    # With Anthropic API for chat + tool use
    ANTHROPIC_API_KEY=sk-... python examples/07_stdio_client.py --chat
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def discover(session: ClientSession) -> None:
    """List everything the server exposes."""

    # ── Tools ──────────────────────────────────────────────────
    tools_resp = await session.list_tools()
    print(f"\n  Tools ({len(tools_resp.tools)}):")
    for t in tools_resp.tools:
        print(f"    - {t.name}: {t.description}")

    # ── Resources ──────────────────────────────────────────────
    resources_resp = await session.list_resources()
    print(f"\n  Resources ({len(resources_resp.resources)}):")
    for r in resources_resp.resources:
        print(f"    - {r.uri}: {r.name}")

    # ── Prompts ────────────────────────────────────────────────
    prompts_resp = await session.list_prompts()
    print(f"\n  Prompts ({len(prompts_resp.prompts)}):")
    for p in prompts_resp.prompts:
        print(f"    - {p.name}: {p.description}")


async def call_tools(session: ClientSession) -> None:
    """Call a few tools and print results."""
    print("\n--- Calling tools ---")

    # Call the 'add' tool
    result = await session.call_tool("add", {"a": 17, "b": 25})
    print(f"\n  add(17, 25) = {result.content[0].text}")

    # Call the 'reverse_string' tool
    result = await session.call_tool("reverse_string", {"text": "Hello MCP"})
    print(f"  reverse_string('Hello MCP') = {result.content[0].text}")


async def read_resources(session: ClientSession) -> None:
    """Read a couple of resources."""
    print("\n--- Reading resources ---")

    result = await session.read_resource("info://about")
    print(f"\n  info://about -> {result.contents[0].text}")

    result = await session.read_resource("greeting://World")
    print(f"  greeting://World -> {result.contents[0].text}")


async def chat_loop(session: ClientSession) -> None:
    """Interactive chat with Anthropic API + MCP tool use."""
    try:
        import anthropic
    except ImportError:
        print("Install anthropic: pip install anthropic", file=sys.stderr)
        return

    client = anthropic.Anthropic()

    # Format MCP tools for the Anthropic API
    tools_resp = await session.list_tools()
    tools = [
        {
            "name": t.name,
            "description": t.description or "",
            "input_schema": t.inputSchema,
        }
        for t in tools_resp.tools
    ]

    messages = []
    print("\n--- Chat (type 'quit' to exit) ---\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            break

        messages.append({"role": "user", "content": user_input})

        # Call Claude with MCP tools available
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=messages,
            tools=tools,
        )

        # Process response — handle tool calls in a loop
        while response.stop_reason == "tool_use":
            assistant_content = response.content
            messages.append({"role": "assistant", "content": assistant_content})

            tool_results = []
            for block in assistant_content:
                if block.type == "tool_use":
                    print(f"  [calling {block.name}({json.dumps(block.input)})]")
                    result = await session.call_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result.content[0].text,
                    })

            messages.append({"role": "user", "content": tool_results})
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=messages,
                tools=tools,
            )

        # Print the final text response
        for block in response.content:
            if hasattr(block, "text"):
                print(f"Assistant: {block.text}")
        messages.append({"role": "assistant", "content": response.content})


async def main(chat: bool = False) -> None:
    # Point to the basic server example
    server_script = str(Path(__file__).parent / "01_basic_server.py")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[server_script],
    )

    print("Connecting to MCP server...")
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Connected!")

            await discover(session)

            if chat:
                await chat_loop(session)
            else:
                await call_tools(session)
                await read_resources(session)

    print("\nDone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MCP stdio client demo")
    parser.add_argument("--chat", action="store_true", help="Enable interactive chat with Anthropic API")
    args = parser.parse_args()
    asyncio.run(main(chat=args.chat))
