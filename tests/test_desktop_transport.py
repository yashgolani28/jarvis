"""Exercise the real FastAPI transport with fake audio/model services."""
import importlib.util
import sys
import unittest
import tempfile
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "agent"))
TOKEN = "test-token-" + "x" * 40
ORIGIN = {"Origin":"http://localhost:5173"}


class FakeAgent:
    async def run_task_stream(self, prompt, request_approval=None):
        yield {"type":"status", "status":"THINKING"}
        decision = await request_approval("write_file", {"content":prompt})
        yield {"type":"content", "delta":"approved" if decision else "denied"}
    async def run_task(self, prompt):
        return "non-interactive"


class FakeWake:
    def __init__(self, callback): pass
    def start(self): pass
    def stop(self): pass


async def noop(*args, **kwargs): pass

async def sample_tool(args): return {"ok":True}


def module(name, **attrs):
    stub = ModuleType(name)
    stub.__dict__.update(attrs)
    return stub


class TransportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        stubs = {
            "core.tool_registry":module("core.tool_registry", registry=SimpleNamespace(get_tool=lambda name:sample_tool, metadata={"demo":SimpleNamespace(require_approval=False,parameters=lambda:None)})),
            "core.config":module("core.config", settings=SimpleNamespace(APP_NAME="Test", JARVIS_ACCESS_TOKEN=TOKEN, WORKFLOW_STORE_PATH=str(Path(temp.name)/"runs.db"), MCP_SERVERS_JSON="")),
            "services.agent_service":module("services.agent_service", AgentService=FakeAgent),
            "services.db_service":module("services.db_service", db_service=SimpleNamespace(log_action=lambda *a:None, get_logs=lambda:[])),
            "services.voice_engine":module("services.voice_engine", voice_engine=SimpleNamespace(stop=lambda:None, speak=noop, listen=noop)),
            "services.wakeword_service":module("services.wakeword_service", WakeWordService=FakeWake),
            "services.provider_service":module("services.provider_service", provider_service=SimpleNamespace(ensure_model_pulled=noop)),
            "services.audio_manager":module("services.audio_manager", audio_manager=SimpleNamespace(start=lambda:None)),
        }
        self.modules = patch.dict(sys.modules, stubs)
        self.modules.start()
        self.addCleanup(self.modules.stop)
        spec = importlib.util.spec_from_file_location("jarvis_transport_test", ROOT / "services/agent/main.py")
        main = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(main)
        self.client = TestClient(main.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def authenticate(self, socket):
        socket.send_json({"type":"AUTH","token":TOKEN})
        self.assertEqual(socket.receive_json()["type"], "authenticated")

    def test_http_auth(self):
        self.assertEqual(self.client.get("/logs").status_code, 401)
        self.assertEqual(self.client.get("/logs", headers={"Authorization":f"Bearer {TOKEN}"}).status_code, 200)

    def test_origin_and_token(self):
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect("/ws", headers={"Origin":"https://untrusted.example"}): pass
        with self.client.websocket_connect("/ws", headers=ORIGIN) as socket:
            socket.send_json({"type":"AUTH","token":"bad"})
            with self.assertRaises(WebSocketDisconnect):
                socket.receive_json()

    def test_approve_deny_and_cancel(self):
        with self.client.websocket_connect("/ws", headers=ORIGIN) as socket:
            self.authenticate(socket)
            for approved in [False, True]:
                socket.send_json({"prompt":"example"})
                self.assertEqual(socket.receive_json()["status"],"THINKING")
                req = socket.receive_json()
                self.assertEqual(req["type"], "approval_requested")
                self.assertEqual(req["arguments"], {"content":"example"})
                socket.send_json({"type":"APPROVAL_DECISION","request_id":"wrong","approved":True})
                socket.send_json({"type":"APPROVAL_DECISION","request_id":req["request_id"],"approved":approved})
                self.assertEqual(socket.receive_json()["type"],"approval_closed")
                self.assertEqual(socket.receive_json()["delta"],"approved" if approved else "denied")
                self.assertEqual(socket.receive_json()["status"],"IDLE")
            socket.send_json({"prompt":"cancel me"})
            self.assertEqual(socket.receive_json()["status"],"THINKING")
            req = socket.receive_json()
            socket.send_json({"type":"CANCEL"})
            self.assertEqual(socket.receive_json()["type"],"approval_closed")
            self.assertEqual(socket.receive_json()["status"],"IDLE")
            socket.send_json({"type":"APPROVAL_DECISION","request_id":req["request_id"],"approved":True})
            socket.send_json({"prompt":"new task"})
            self.assertEqual(socket.receive_json()["status"],"THINKING")
            self.assertNotEqual(socket.receive_json()["request_id"], req["request_id"])

    def test_workflow_transport(self):
        with self.client.websocket_connect("/ws", headers=ORIGIN) as socket:
            self.authenticate(socket)
            socket.send_json({"type":"WORKFLOW_START","workflow":{"name":"demo","steps":[{"tool":"demo","arguments":{}}]}})
            self.assertEqual(socket.receive_json()["status"], "EXECUTING_TOOL")
            self.assertEqual(socket.receive_json()["type"],"workflow_started")
            self.assertEqual(socket.receive_json()["state"],"running")
            self.assertEqual(socket.receive_json()["state"],"completed")
            self.assertEqual(socket.receive_json()["type"],"workflow_finished")
            self.assertEqual(socket.receive_json()["status"],"IDLE")

    def test_workflow_library(self):
        with self.client.websocket_connect("/ws", headers=ORIGIN) as socket:
            self.authenticate(socket)
            plan={"name":"demo","steps":[{"tool":"demo","arguments":{}}]}
            socket.send_json({"type":"WORKFLOW_SAVE","workflow":plan})
            library=socket.receive_json()
            self.assertEqual(library["templates"][0]["plan"],plan)
            socket.send_json({"type":"WORKFLOW_DELETE","id":library["templates"][0]["id"]})
            self.assertEqual(socket.receive_json()["templates"],[])
            socket.send_json({"type":"WORKFLOW_START","workflow":plan})
            while socket.receive_json().get("status") != "IDLE": pass
            socket.send_json({"type":"WORKFLOW_LIST"})
            self.assertEqual(socket.receive_json()["runs"][0]["state"],"completed")

    def test_second_session_rejected(self):
        with self.client.websocket_connect("/ws", headers=ORIGIN) as first:
            self.authenticate(first)
            with self.client.websocket_connect("/ws", headers=ORIGIN) as second:
                second.send_json({"type":"AUTH","token":TOKEN})
                with self.assertRaises(WebSocketDisconnect):
                    second.receive_json()
