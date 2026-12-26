import asyncio
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "agent"))
from core.execution_policy import path_is_within, invoke_registered_tool, MAX_TOOL_ROUNDS


class PolicyTests(unittest.TestCase):
    def test_path_containment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "approved"
            root.mkdir()
            sibling = root.with_name("approved-other")
            sibling.mkdir()
            self.assertTrue(path_is_within(root / "new.txt", [root]))
            self.assertFalse(path_is_within(sibling / "file.txt", [root]))
            self.assertFalse(path_is_within(root / ".." / "other.txt", [root]))
            self.assertFalse(path_is_within(root, []))

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "approved"
            root.mkdir()
            outside = Path(directory) / "outside"
            outside.mkdir()
            try:
                (root / "link").symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest("Symlink creation is unavailable")
            self.assertFalse(path_is_within(root / "link" / "file.txt", [root]))

    def test_dispatch(self):
        calls = []
        async def handler(args):
            calls.append(args)
            return {"ok": True}

        def schema(value):
            return value

        registry = SimpleNamespace(
            get_tool=lambda name: handler if name in {"read", "write"} else None,
            metadata={
                "read": SimpleNamespace(require_approval=False, parameters=schema),
                "write": SimpleNamespace(require_approval=True, parameters=schema),
            },
        )
        self.assertEqual(asyncio.run(invoke_registered_tool(registry, "write", {"value": 1}))["error"], "approval_required")
        self.assertEqual(calls, [])
        self.assertEqual(asyncio.run(invoke_registered_tool(registry, "missing", {}))["error"], "unknown_tool")
        self.assertEqual(asyncio.run(invoke_registered_tool(registry, "read", []))["error"], "invalid_arguments")
        self.assertEqual(asyncio.run(invoke_registered_tool(registry, "read", "not-json"))["error"], "tool_execution_failed")
        self.assertEqual(asyncio.run(invoke_registered_tool(registry, "read", '{"value": 3}')), {"ok": True})
        self.assertEqual(calls, [3])

    def test_round_budget(self):
        self.assertEqual(MAX_TOOL_ROUNDS, 8)


if __name__ == "__main__":
    unittest.main()
