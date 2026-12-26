"""Synthetic orchestration microbenchmark, not an LLM or network benchmark."""
import asyncio
import json
import platform
import statistics
import tempfile
import time
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"services/agent"))
from core.workflow import run_workflow
from core.workflow_store import WorkflowStore


async def main():
    async def no_op(args):
        return {"ok":True}
    registry=SimpleNamespace(get_tool=lambda name:no_op,
        metadata={"noop":SimpleNamespace(require_approval=False,parameters=lambda:None)})
    plan={"name":"synthetic","steps":[{"tool":"noop","arguments":{}}]*3}
    timings=[]
    with tempfile.TemporaryDirectory() as d:
        store=WorkflowStore(Path(d)/"bench.sqlite3")
        for i in range(110):
            started=time.perf_counter()
            async for event in run_workflow(registry,plan):
                store.record(event)
            if i>=10:
                timings.append((time.perf_counter()-started)*1000)
    ordered=sorted(timings)
    print(json.dumps({"benchmark":"3 no-op tools + persisted metadata per run",
        "environment":{"platform":platform.system(),"python":platform.python_version()},
        "warmup_runs":10,"measured_runs":len(timings),"steps_per_run":3,
        "p50_ms":round(statistics.median(timings),3),
        "p95_ms":round(ordered[94],3),
        "mean_ms":round(statistics.mean(timings),3),"max_ms":round(max(timings),3)},indent=2))


if __name__=="__main__":
    asyncio.run(main())
