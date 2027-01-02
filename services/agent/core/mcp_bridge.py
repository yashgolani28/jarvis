"""Opt-in MCP bridge for explicitly configured, trusted local Python servers."""
import asyncio
import json
import sys
from pathlib import Path
from pydantic import BaseModel, Field

MAX_OUTPUT = 32768


class MCPCall(BaseModel):
    server: str = Field(min_length=1, max_length=64)
    tool: str = Field(min_length=1, max_length=100)
    arguments: dict


def parse_servers(raw):
    if not raw:
        return {}
    config = json.loads(raw)
    if not isinstance(config, dict) or len(config) > 10:
        raise ValueError("MCP config must be an object with up to 10 server aliases")
    result = {}
    for alias, entry in config.items():
        if not isinstance(alias,str) or not alias or len(alias)>64 or not isinstance(entry,dict):
            raise ValueError("Invalid MCP server")
        if set(entry) != {"script","tools"} or not isinstance(entry["script"],str):
            raise ValueError("MCP servers require a script and tool allowlist")
        path = Path(entry["script"])
        tools = entry["tools"]
        if (not path.is_absolute() or path.suffix.lower() != ".py" or not path.is_file()
                or not isinstance(tools,list) or not 1 <= len(tools) <= 30
                or any(not isinstance(t,str) or not t or len(t)>100 for t in tools)):
            raise ValueError("Use a trusted absolute Python file and explicit tool names")
        result[alias] = (str(path.resolve()), frozenset(tools))
    return result


async def call_local_server(script, name, args):
    # Optional dependency. User launches only explicitly configured scripts.
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=[script], env={})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, args)
            return result.model_dump(mode="json")


def register_mcp_bridge(registry, raw, transport=call_local_server):
    servers = parse_servers(raw)
    if not servers:
        return False

    @registry.register(name="mcp_call",
        description="Invoke an allowlisted local MCP tool. Configured aliases: " + ", ".join(
            alias + ": " + ", ".join(sorted(tools)) for alias, (_,tools) in servers.items()),
        parameters=MCPCall, require_approval=True)
    async def mcp_call(args):
        selected = servers.get(args.server)
        if selected is None or args.tool not in selected[1]:
            return {"error":"mcp_tool_not_allowed"}
        if len(json.dumps(args.arguments, ensure_ascii=True).encode()) > 65536:
            return {"error":"mcp_arguments_too_large"}
        try:
            result = await asyncio.wait_for(transport(selected[0],args.tool,args.arguments), timeout=30)
            payload = json.dumps(result, ensure_ascii=True, allow_nan=False)
            if len(payload.encode()) > MAX_OUTPUT:
                return {"error":"mcp_result_too_large"}
            if result.get("isError"):
                return {"error":"mcp_tool_failed"}
            return {"result":result}
        except Exception:
            return {"error":"mcp_call_failed"}

    return True
