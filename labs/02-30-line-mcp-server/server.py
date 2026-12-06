# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.2"]
# ///
"""AI Magic - Lab 2: a 30-line MCP server. It gives any MCP client (Claude Code, Claude Desktop,
an IDE) two tools over your own notes folder. Run: uv run server.py  (it waits on stdin for a client)."""
import pathlib
from mcp.server.mcpserver import MCPServer

NOTES = pathlib.Path(__file__).parent / "notes"
mcp = MCPServer("ai-magic-notes")


@mcp.tool()
def list_notes() -> list[str]:
    """List the names of the notes in the notes folder."""
    return sorted(p.stem for p in NOTES.glob("*.md"))


@mcp.tool()
def read_note(name: str) -> str:
    """Read one note by name (as returned by list_notes)."""
    p = (NOTES / f"{name}.md").resolve()
    if p.parent != NOTES.resolve() or not p.exists():
        return f"No note called {name!r}."
    return p.read_text()


if __name__ == "__main__":
    mcp.run()  # stdio transport: the client starts this process and talks to it over stdin/stdout
