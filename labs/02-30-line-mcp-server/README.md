# Lab 2 - A 30-line MCP server 🧪

<p align="center"><img src="../../assets/cards/lab-02.png" width="720" alt="AI Magic Lab 2 card: a 30-line MCP server"/></p>

**🧒 Like I'm 5:** Like putting a standard plug on your toy so it fits every socket in the house.

**Time:** about 20 minutes. **Cost:** free (no API key needed). **Level:** Beginner.

## Why

On 25 November 2024 Anthropic published the [Model Context Protocol](https://www.anthropic.com/news/model-context-protocol):
one way for any AI app to use any tool. Within a year OpenAI, Google and Microsoft had adopted it, and in
December 2025 it moved to a neutral foundation. You write a tool once as an MCP server, and every MCP client can use it.

## Run it

You need [uv](https://docs.astral.sh/uv/). Both scripts declare their own dependency.

```bash
uv run try_it.py      # starts server.py as a client would, lists its tools and calls them
```

Then plug it into a real client. With [Claude Code](https://claude.com/claude-code):

```bash
claude mcp add ai-magic-notes -- uv run "$(pwd)/server.py"
claude            # then ask: "what notes do I have, and what does the mcp one say?"
```

Add your own `.md` files to `notes/` and ask again.

## What to look for

1. **The tool description is the docstring.** The model only knows what a tool does from its name, its argument types and that one line. Change the docstring and watch how the model's use changes.
2. **Stdio transport.** The client starts the server as a child process and they talk JSON over stdin and stdout. Nothing listens on the network.
3. **The server, not the model, sets the boundary.** `read_note('../server')` is refused by the code. A tool should never trust the arguments a model sends it.

## What changed by 2026

Version 2 of the Python SDK renamed `FastMCP` to `MCPServer` (`from mcp.server.mcpserver import MCPServer`);
the decorator style stayed the same. Most 2025 tutorials still show the old import, which now fails with a
clear error that points to the migration guide.

## Read more

- [Anthropic: Introducing the Model Context Protocol](https://www.anthropic.com/news/model-context-protocol) (November 2024)
- [modelcontextprotocol.io](https://modelcontextprotocol.io) - the specification and the SDKs
- [MCP joins the Agentic AI Foundation](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation) (December 2025)

<sub>🤝 <b>AI collaboration:</b> lab script and page written with Claude Code; reviewed, edited and approved by me before publishing - see <a href="../../README.md#-ai-collaboration">AI Collaboration</a>.</sub>
