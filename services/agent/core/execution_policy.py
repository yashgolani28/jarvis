"""Small, dependency-free policy boundary for model-generated tool calls."""
import json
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


async def invoke_registered_tool(registry, name, raw_arguments):
    """Validate inputs and fail closed for actions needing explicit approval.

    The current desktop client does not have a verified approval transport.
    Do not execute approval-required tools until that contract is implemented.
    """
    tool = registry.get_tool(name)
    metadata = registry.metadata.get(name)
    if tool is None or metadata is None:
        return {"error": "unknown_tool", "tool": name}
    if metadata.require_approval:
        return {"error": "approval_required", "tool": name,
                "message": "This action is blocked until interactive approval is available."}
    try:
        arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
        if not isinstance(arguments, dict):
            return {"error": "invalid_arguments", "tool": name}
        validated = metadata.parameters(**arguments)
        return await tool(validated)
    except Exception:
        return {"error": "tool_execution_failed", "tool": name}
