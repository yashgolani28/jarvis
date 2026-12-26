"""Bounded deterministic workflows, using the same policy as model tool calls."""
import json
import time
import uuid
from core.execution_policy import invoke_registered_tool

MAX_STEPS = 12
MAX_PLAN_BYTES = 65536


def validate_workflow(plan):
    if not isinstance(plan, dict):
        raise ValueError("Workflow must be an object.")
    name, steps = plan.get("name"), plan.get("steps")
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        raise ValueError("Workflow name must be 1 to 100 characters.")
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError("Provide 1 to 12 steps.")
    for step in steps:
        if not isinstance(step, dict) or set(step) != {"tool", "arguments"}:
            raise ValueError("Each step requires tool and arguments only.")
        if not isinstance(step["tool"], str) or not step["tool"] or len(step["tool"]) > 100:
            raise ValueError("Invalid tool name.")
        if not isinstance(step["arguments"], dict):
            raise ValueError("Tool arguments must be an object.")
    snapshot = json.dumps({"name":name, "steps":steps}, allow_nan=False, ensure_ascii=True)
    if len(snapshot.encode("utf-8")) > MAX_PLAN_BYTES:
        raise ValueError("Workflow exceeds 64 KiB.")
    return json.loads(snapshot)


async def run_workflow(registry, plan, request_approval=None):
    """Stream run and step events. Stop on first tool error or rejection."""
    plan = validate_workflow(plan)
    run_id = str(uuid.uuid4())
    yield {"type":"workflow_started", "run_id":run_id, "name":plan["name"], "total":len(plan["steps"])}
    for index, step in enumerate(plan["steps"], 1):
        name = step["tool"]
        yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name, "state":"running"}
        started = time.perf_counter()
        result = await invoke_registered_tool(registry, name, step["arguments"], request_approval)
        elapsed = round((time.perf_counter() - started) * 1000)
        failed = isinstance(result, dict) and ("error" in result or result.get("status") in ("failed", "error"))
        try:
            serialized = json.dumps(result, ensure_ascii=True, allow_nan=False)
            # Never stream unbounded data to the desktop.
            display = result if len(serialized.encode("utf-8")) <= 32768 else {"notice":"Result exceeded display limit."}
        except (ValueError, TypeError):
            display = {"notice":"Tool result is not JSON serializable."}
            failed = True
        yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name,
               "state":"failed" if failed else "completed", "elapsed_ms":elapsed, "result":display}
        if failed:
            yield {"type":"workflow_finished", "run_id":run_id, "state":"failed", "completed":index-1}
            return
    yield {"type":"workflow_finished", "run_id":run_id, "state":"completed", "completed":len(plan["steps"])}
