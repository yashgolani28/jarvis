import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"services/agent"))
from core.workflow_store import WorkflowStore


class StoreTests(unittest.TestCase):
    def test_persistent_metadata_only(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"runs.db"
            s=WorkflowStore(path)
            s.record({"type":"workflow_started","run_id":"r1","name":"check","total":1})
            s.record({"type":"workflow_step","run_id":"r1","step":1,"tool":"demo","state":"completed","elapsed_ms":3,"result":"SECRET-TEST"})
            s.record({"type":"workflow_finished","run_id":"r1","state":"completed","completed":1})
            runs=WorkflowStore(path).snapshot()["runs"]
            self.assertEqual(runs[0]["state"],"completed")
            self.assertEqual(runs[0]["steps"][0]["elapsed_ms"],3)
            self.assertNotIn("SECRET-TEST",json.dumps(runs))
            self.assertNotIn(b"SECRET-TEST",path.read_bytes())

    def test_cancel_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"runs.db"
            s=WorkflowStore(path)
            for run in ("cancel","crash"):
                s.record({"type":"workflow_started","run_id":run,"name":"demo","total":1})
                s.record({"type":"workflow_step","run_id":run,"step":1,"tool":"read","state":"running"})
            s.interrupt("cancel","cancelled")
            runs={r["id"]:r for r in WorkflowStore(path).snapshot()["runs"]}
            self.assertEqual(runs["crash"]["state"],"interrupted")
            self.assertEqual(runs["cancel"]["steps"][0]["state"],"cancelled")

    def test_templates(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"runs.db"
            s=WorkflowStore(path)
            plan={"name":"test","steps":[{"tool":"demo","arguments":{}}]}
            tid=s.save_template(plan)
            self.assertEqual(WorkflowStore(path).snapshot()["templates"][0]["plan"],plan)
            self.assertTrue(s.delete_template(tid))
            self.assertFalse(s.delete_template(tid))
            with self.assertRaises(ValueError):
                s.save_template({})


    def test_skipped_step_not_counted_as_completed(self):
        with tempfile.TemporaryDirectory() as d:
            s=WorkflowStore(Path(d)/"runs.db")
            s.record({"type":"workflow_started","run_id":"r","name":"branch","total":3})
            for i,state in enumerate(("completed","skipped","completed"),1):
                s.record({"type":"workflow_step","run_id":"r","step":i,"tool":"test","state":state})
            self.assertEqual(s.snapshot()["runs"][0]["completed"],2)

    def test_late_events_cannot_reopen_cancelled_or_completed_run(self):
        with tempfile.TemporaryDirectory() as d:
            s=WorkflowStore(Path(d)/"runs.db")
            s.record({"type":"workflow_started","run_id":"r","name":"test","total":1})
            step={"type":"workflow_step","run_id":"r","step":1,"tool":"read"}
            s.record({**step,"state":"running"})
            s.interrupt("r","cancelled")
            s.record({**step,"state":"completed"})
            s.record({"type":"workflow_finished","run_id":"r","state":"completed","completed":1})
            run=s.snapshot()["runs"][0]
            self.assertEqual((run["state"],run["completed"],run["steps"][0]["state"]),("cancelled",0,"cancelled"))
            s.record({"type":"workflow_started","run_id":"r2","name":"test","total":1})
            s.record({**step,"run_id":"r2","state":"completed"})
            s.record({**step,"run_id":"r2","state":"running"})
            self.assertEqual(s.snapshot()["runs"][0]["steps"][0]["state"],"completed")
