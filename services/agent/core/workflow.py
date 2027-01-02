"""Bounded deterministic workflows, using the same policy as model tool calls."""
import json
import time
import uuid
from core.execution_policy import invoke_registered_tool

MAX_STEPS = 12
MAX_PLAN_BYTES = 65536
MAX_RESULT_BYTES = 32768
MAX_REFERENCE_DEPTH = 24


def validate_references(value, current, depth=0):
    if depth > MAX_REFERENCE_DEPTH:
        raise ValueError("Arguments exceed nesting limit.")
    if isinstance(value, dict):
        if "$step" in value:
            if set(value) != {"$step", "path"} or type(value["$step"]) is not int or not 1 <= value["$step"] < current:
                raise ValueError("Reference must target an earlier step.")
            path = value["path"]
            if not isinstance(path, list) or len(path) > MAX_REFERENCE_DEPTH or any(
                type(key) not in (str, int) or (type(key) is int and key < 0) for key in path
            ):
                raise ValueError("Invalid reference path.")
        else:
            for child in value.values():
                validate_references(child, current, depth+1)
    elif isinstance(value, list):
        for child in value:
            validate_references(child, current, depth+1)


def resolve_arguments(value, results):
    if isinstance(value, dict):
        if "$step" in value:
            if value["$step"] not in results:
                raise ValueError("Referenced result unavailable.")
            target = results[value["$step"]]
            for key in value["path"]:
                if type(key) is str and isinstance(target, dict) and key in target:
                    target = target[key]
                elif type(key) is int and isinstance(target, list) and key < len(target):
                    target = target[key]
                else:
                    raise ValueError("Reference path does not exist.")
            return target
        return {key:resolve_arguments(child, results) for key,child in value.items()}
    if isinstance(value, list):
        return [resolve_arguments(child, results) for child in value]
    return value


def validate_workflow(plan):
    if not isinstance(plan, dict):
        raise ValueError("Workflow must be an object.")
    name, steps = plan.get("name"), plan.get("steps")
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        raise ValueError("Workflow name must be 1 to 100 characters.")
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError("Provide 1 to 12 steps.")
    for index, step in enumerate(steps, 1):
        if not isinstance(step, dict) or not {"tool", "arguments"} <= set(step) <= {"tool", "arguments", "when", "timeout_seconds"}:
            raise ValueError("Each step requires tool and arguments, with optional when and timeout_seconds.")
        if not isinstance(step["tool"], str) or not step["tool"] or len(step["tool"]) > 100:
            raise ValueError("Invalid tool name.")
        if not isinstance(step["arguments"], dict):
            raise ValueError("Tool arguments must be an object.")
        validate_references(step["arguments"], index)
        if "timeout_seconds" in step:
            timeout=step["timeout_seconds"]
            if type(timeout) not in (int,float) or not 0.01 <= timeout <= 120:
                raise ValueError("Tool timeout must be between 0.01 and 120 seconds.")
        if "when" in step:
            condition = step["when"]
            if (not isinstance(condition, dict) or set(condition) != {"ref", "equals"}
                or not isinstance(condition["ref"], dict) or "$step" not in condition["ref"]
                or type(condition["equals"]) not in (str, int, float, bool, type(None))):
                raise ValueError("Condition requires a prior result reference and scalar equals.")
            validate_references(condition["ref"], index)
    snapshot = json.dumps({"name":name, "steps":steps}, allow_nan=False, ensure_ascii=True)
    if len(snapshot.encode("utf-8")) > MAX_PLAN_BYTES:
        raise ValueError("Workflow exceeds 64 KiB.")
    return json.loads(snapshot)


async def run_workflow(registry, plan, request_approval=None):
    """Stream run and step events. Stop on first tool error or rejection."""
    plan = validate_workflow(plan)
    run_id = str(uuid.uuid4())
    yield {"type":"workflow_started", "run_id":run_id, "name":plan["name"], "total":len(plan["steps"])}
    # Preflight the entire plan before any action can have side effects.
    for index, step in enumerate(plan["steps"], 1):
        name = step["tool"]
        if name not in registry.metadata or registry.get_tool(name) is None:
            yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name,
                   "state":"failed", "elapsed_ms":0, "result":{"error":"unknown_tool","tool":name}}
            yield {"type":"workflow_finished", "run_id":run_id, "state":"failed", "completed":0}
            return
    results = {}
    completed = 0
    for index, step in enumerate(plan["steps"], 1):
        name = step["tool"]
        yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name, "state":"running"}
        started = time.perf_counter()
        try:
            if "when" in step:
                condition = step["when"]
                actual = resolve_arguments(condition["ref"], results)
                expected = condition["equals"]
                if type(actual) is not type(expected) or actual != expected:
                    yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name,
                           "state":"skipped", "elapsed_ms":0}
                    continue
            resolved = resolve_arguments(step["arguments"], results)
            # Roundtrip to detach references from retained tool output, and cap expansion.
            raw = json.dumps(resolved, ensure_ascii=True, allow_nan=False)
            if len(raw.encode("utf-8")) > MAX_PLAN_BYTES or not isinstance(resolved, dict):
                raise ValueError("Resolved arguments exceed limit or are not an object.")
            resolved = json.loads(raw)
        except (ValueError, TypeError, RecursionError):
            result = {"error":"reference_resolution_failed"}
        else:
            result = await invoke_registered_tool(registry, name, resolved, request_approval, timeout_seconds=step.get("timeout_seconds"))
        elapsed = round((time.perf_counter() - started) * 1000)
        failed = isinstance(result, dict) and ("error" in result or result.get("status") in ("failed", "error"))
        try:
            serialized = json.dumps(result, ensure_ascii=True, allow_nan=False)
            # Never stream unbounded data to the desktop.
            if len(serialized.encode("utf-8")) <= MAX_RESULT_BYTES:
                display = result
                if not failed:
                    results[index] = json.loads(serialized)
            else:
                display = {"notice":"Result exceeded display and reference limit."}
        except (ValueError, TypeError):
            display = {"notice":"Tool result is not JSON serializable."}
            failed = True
        yield {"type":"workflow_step", "run_id":run_id, "step":index, "tool":name,
               "state":"failed" if failed else "completed", "elapsed_ms":elapsed, "result":display}
        if failed:
            yield {"type":"workflow_finished", "run_id":run_id, "state":"failed", "completed":completed}
            return
        completed += 1
    yield {"type":"workflow_finished", "run_id":run_id, "state":"completed", "completed":completed}
