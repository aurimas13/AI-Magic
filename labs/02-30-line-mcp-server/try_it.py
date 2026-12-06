# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.2"]
# ///
"""Lab 2 test client: starts server.py the way Claude Code would, lists its tools and calls them.
Run: uv run try_it.py   (no API key needed - this is the protocol on its own)."""
import asyncio, pathlib, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = pathlib.Path(__file__).parent


async def main() -> None:
    params = StdioServerParameters(command="uv", args=["run", "--quiet", str(HERE / "server.py")])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools the server offers:")
            for t in tools.tools:
                print(f"  - {t.name}: {t.description}")
            names = await session.call_tool("list_notes", {})
            print("\nlist_notes ->", ", ".join(c.text for c in names.content))
            note = await session.call_tool("read_note", {"name": "mcp"})
            print("\nread_note('mcp') ->\n" + note.content[0].text)
            sneaky = await session.call_tool("read_note", {"name": "../server"})
            print("read_note('../server') ->", sneaky.content[0].text, "(the server refuses to leave its folder)")


if __name__ == "__main__":
    asyncio.run(main())
