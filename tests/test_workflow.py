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
          metadata={"write":SimpleNamespace(require_approval=True,parameters=lambda:None)})
        events = [event async for event in run_workflow(registry,{"name":"test","steps":[{"tool":"write","arguments":{}}]})]
        self.assertEqual(called,[])
        self.assertEqual(events[-1]["state"],"failed")
        self.assertEqual(events[2]["result"]["error"],"approval_required")
