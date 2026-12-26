"""Explicit opt-in read-only MCP demo; no external network or files."""
from mcp.server.fastmcp import FastMCP

app = FastMCP("Jarvis Demo")

@app.tool()
def add(left: float, right: float) -> float:
    return left + right

if __name__ == "__main__":
    app.run(transport="stdio")
