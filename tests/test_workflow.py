import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services/agent"))
from core.workflow import run_workflow, validate_workflow


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    def test_validation(self):
        for invalid in [None, {}, {"name":"x","steps":[]}, {"name":"x","steps":[{"tool":"x","arguments":[]}]}]:
            with self.assertRaises(ValueError):
                validate_workflow(invalid)
        step = {"tool":"read","arguments":{}}
        with self.assertRaises(ValueError):
            validate_workflow({"name":"too many","steps":[step]*13})

    async def test_runs_in_order_and_stops(self):
        called = []
        async def handler(args):
            called.append(args)
            return {"error":"failed"} if args == 2 else {"ok":True}
        registry = SimpleNamespace(get_tool=lambda name:handler,
          metadata={"read":SimpleNamespace(require_approval=False,parameters=lambda value:value)})
        plan = {"name":"test","steps":[{"tool":"read","arguments":{"value":n}} for n in [1,2,3]]}
        events = [event async for event in run_workflow(registry,plan)]
        self.assertEqual(called,[1,2])
        self.assertEqual(events[-1]["state"],"failed")
        self.assertEqual(events[-1]["completed"],1)
        self.assertGreaterEqual(events[2]["elapsed_ms"],0)

    async def test_missing_approval_stops_workflow(self):
        called = []
        async def handler(args):
            called.append(args)
        registry = SimpleNamespace(get_tool=lambda name:handler,
          metadata={"write":SimpleNamespace(require_approval=True,parameters=lambda:SimpleNamespace(model_dump=lambda **kw:{}))})
        events = [event async for event in run_workflow(registry,{"name":"test","steps":[{"tool":"write","arguments":{}}]})]
        self.assertEqual(called,[])
        self.assertEqual(events[-1]["state"],"failed")
        self.assertEqual(events[2]["result"]["error"],"approval_required")

    async def test_step_reference_and_approval(self):
        from pydantic import BaseModel
        class Args(BaseModel):
            value: str
        calls=[]
        async def read(args):
            return {"items":[{"name":"report"}]}
        async def write(args):
            calls.append(args.value)
            return {"ok":True}
        async def approve(name,args):
            self.assertEqual(name,"write")
            self.assertEqual(args,{"value":"report"})
            return True
        registry=SimpleNamespace(get_tool=lambda n:{"read":read,"write":write}[n],metadata={
            "read":SimpleNamespace(require_approval=False,parameters=lambda:None),
            "write":SimpleNamespace(require_approval=True,parameters=Args)})
        plan={"name":"chain","steps":[{"tool":"read","arguments":{}},
              {"tool":"write","arguments":{"value":{"$step":1,"path":["items",0,"name"]}}}]}
        events=[e async for e in run_workflow(registry,plan,approve)]
        self.assertEqual(calls,["report"])
        self.assertEqual(events[-1]["state"],"completed")
        plan["steps"][1]["arguments"]["value"]["path"]=["missing"]
        events=[e async for e in run_workflow(registry,plan,approve)]
        self.assertEqual(calls,["report"])
        self.assertEqual(events[-2]["result"]["error"],"reference_resolution_failed")
        self.assertEqual(events[-1]["completed"],1)

    def test_reject_forward_and_invalid_reference(self):
        for ref in [{"$step":1,"path":[]},{"$step":True,"path":[]},{"$step":0,"path":[]},{"$step":1,"path":[-1]}]:
            with self.assertRaises(ValueError):
                validate_workflow({"name":"bad","steps":[{"tool":"read","arguments":{"value":ref}}]})


    async def test_condition_skips_without_approval_and_counts_completed(self):
        calls=[]
        async def read(args):
            return {"approved":False}
        async def write(args):
            calls.append("write")
            return {"ok":True}
        async def approve(name,args):
            calls.append("approve")
            return True
        registry=SimpleNamespace(get_tool=lambda n:{"read":read,"write":write}[n],metadata={
            "read":SimpleNamespace(require_approval=False,parameters=lambda:None),
            "write":SimpleNamespace(require_approval=True,parameters=lambda:SimpleNamespace(model_dump=lambda **kw:{}))})
        step={"tool":"write","arguments":{},"when":{"ref":{"$step":1,"path":["approved"]},"equals":True}}
        plan={"name":"branch","steps":[{"tool":"read","arguments":{}},step,{"tool":"read","arguments":{}}]}
        events=[e async for e in run_workflow(registry,plan,approve)]
        self.assertEqual(calls,[])
        self.assertEqual(events[4]["state"],"skipped")
        self.assertEqual(events[-1]["completed"],2)
        step["when"]["equals"]=False
        events=[e async for e in run_workflow(registry,plan,approve)]
        self.assertEqual(calls,["approve","write"])
        self.assertEqual(events[-1]["completed"],3)
        step["when"]["ref"]["path"]=["missing"]
        events=[e async for e in run_workflow(registry,plan,approve)]
        self.assertEqual(events[-1]["state"],"failed")
        self.assertEqual(events[-1]["completed"],1)
        step["when"]["ref"]["$step"]=2
        with self.assertRaises(ValueError):
            validate_workflow(plan)

    async def test_tool_timeout_stops_chain(self):
        import asyncio
        cancelled=[]
        async def slow(args):
            try:
                await asyncio.sleep(1)
            finally:
                cancelled.append(True)
        registry=SimpleNamespace(get_tool=lambda n:slow,metadata={"read":SimpleNamespace(require_approval=False,parameters=lambda:None)})
        step={"tool":"read","arguments":{},"timeout_seconds":0.01}
        plan={"name":"timeout","steps":[step,step]}
        events=[e async for e in run_workflow(registry,plan)]
        self.assertEqual(events[-2]["result"]["error"],"tool_timeout")
        self.assertEqual(events[-1]["completed"],0)
        self.assertEqual(cancelled,[True])
        for invalid in (True,0,121,float("nan")):
            step["timeout_seconds"]=invalid
            with self.assertRaises(ValueError):
                validate_workflow(plan)

    async def test_unknown_later_step_prevents_any_execution(self):
        calls=[]
        async def write(args):
            calls.append(args)
        registry=SimpleNamespace(get_tool=lambda n:write if n=="write" else None,
            metadata={"write":SimpleNamespace(require_approval=False,parameters=lambda:None)})
        plan={"name":"typo","steps":[{"tool":"write","arguments":{}},{"tool":"missing","arguments":{}}]}
        events=[e async for e in run_workflow(registry,plan)]
        self.assertEqual(calls,[])
        self.assertEqual(events[-2]["result"]["error"],"unknown_tool")
        self.assertEqual(events[-1]["completed"],0)

