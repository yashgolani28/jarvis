import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "agent"))
from core.approval import ApprovalBroker
from core.auth import ALLOWED_ORIGINS, token_matches
from core.execution_policy import invoke_registered_tool


class ApprovalTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_time_bound_decision(self):
        events = []
        async def send(event):
            events.append(event)
        first, other = ApprovalBroker(send), ApprovalBroker(send)
        task = asyncio.create_task(first.request("write_file", {"path":"notes.txt"}))
        await asyncio.sleep(0)
        request = events[0]
        self.assertEqual(request["arguments"], {"path":"notes.txt"})
        key = request["request_id"]
        self.assertFalse(other.resolve(key, True))
        self.assertFalse(first.resolve("wrong", True))
        self.assertFalse(first.resolve(key, "true"))
        self.assertTrue(first.resolve(key, True))
        self.assertFalse(first.resolve(key, True))
        self.assertTrue(await task)
        self.assertFalse(first.resolve(key, True))

    async def test_timeout_denial_close(self):
        async def noop(event):
            pass
        broker = ApprovalBroker(noop, timeout=.01)
        self.assertFalse(await broker.request("test", {}))
        task = asyncio.create_task(broker.request("test", {}))
        await asyncio.sleep(0)
        broker.close()
        self.assertFalse(await task)
        self.assertFalse(await broker.request("test", {}))

    async def test_dispatch_uses_reviewed_validated_arguments(self):
        executed = []
        class Args:
            def __init__(self, value): self.value = value
            def model_dump(self, mode): return {"value":self.value}
        async def handler(args):
            executed.append(args.value)
            return {"ok":True}
        registry = SimpleNamespace(get_tool=lambda name:handler,
            metadata={"write":SimpleNamespace(require_approval=True, parameters=Args)})
        async def deny(name, args): return False
        async def approve(name, args):
            self.assertEqual((name, args), ("write", {"value":1}))
            return True
        self.assertEqual((await invoke_registered_tool(registry,"write",{"value":1},deny))["error"],"approval_denied")
        self.assertEqual(executed, [])
        self.assertEqual(await invoke_registered_tool(registry,"write",{"value":1},approve),{"ok":True})
        self.assertEqual(executed,[1])

    def test_auth(self):
        self.assertFalse(token_matches("", ""))
        self.assertFalse(token_matches("short","short"))
        self.assertFalse(token_matches("x"*32, "y"*32))
        self.assertTrue(token_matches("x"*32, "x"*32))
        self.assertNotIn("https://untrusted.example", ALLOWED_ORIGINS)
