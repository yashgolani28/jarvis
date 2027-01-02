"""Small, dependency-free policy boundary for model-generated tool calls."""
import json
import asyncio
from pathlib import Path

MAX_TOOL_ROUNDS = 8


def path_is_within(path, approved_folders):
    """Resolve paths before checking containment, including existing symlinks."""
    try:
        candidate = Path(path).expanduser().resolve()
        for folder in approved_folders:
            root = Path(folder).expanduser().resolve()
            if candidate == root or root in candidate.parents:
                return True
        return False
    except (OSError, RuntimeError, TypeError, ValueError):
        return False


async def invoke_registered_tool(registry, name, raw_arguments, request_approval=None, timeout_seconds=None):
    """Validate and bind approval to the exact arguments before execution."""
    tool = registry.get_tool(name)
    metadata = registry.metadata.get(name)
    if tool is None or metadata is None:
        return {"error": "unknown_tool", "tool": name}
    if metadata.require_approval and request_approval is None:
        return {"error": "approval_required", "tool": name}
    try:
        arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
        if not isinstance(arguments, dict):
            return {"error": "invalid_arguments", "tool": name}
        validated = metadata.parameters(**arguments)
        if metadata.require_approval:
            snapshot = validated.model_dump(mode="json")
            if await request_approval(name, snapshot) is not True:
                return {"error":"approval_denied", "tool":name}
            validated = metadata.parameters(**snapshot)
        if timeout_seconds is None:
            return await tool(validated)
        try:
            return await asyncio.wait_for(tool(validated), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            return {"error":"tool_timeout","tool":name}
    except Exception:
        return {"error": "tool_execution_failed", "tool": name}
