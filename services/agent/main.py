import asyncio
import os
from dotenv import load_dotenv

os.environ["HF_HUB_OFFLINE"] = "0"
load_dotenv()

from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from core.approval import ApprovalBroker
from core.auth import ALLOWED_ORIGINS, token_matches
from core.config import settings
from core.tool_registry import registry
from core.workflow import run_workflow, validate_workflow
from core.workflow_store import WorkflowStore
from core.mcp_bridge import register_mcp_bridge
from services.agent_service import AgentService
from services.db_service import db_service
from services.voice_engine import voice_engine
from services.wakeword_service import WakeWordService
from services.provider_service import provider_service

app = FastAPI(title=settings.APP_NAME)
app.add_middleware(CORSMiddleware, allow_origins=list(ALLOWED_ORIGINS),
                   allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
run_lock = asyncio.Lock()
active_session = None


def authorize(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer ") or not token_matches(
            settings.JARVIS_ACCESS_TOKEN, authorization[7:]):
        raise HTTPException(status_code=401, detail="Invalid access token")


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=16000)


class ChatResponse(BaseModel):
    content: str


class DesktopSession:
    def __init__(self, websocket):
        self.websocket = websocket
        self.send_lock = asyncio.Lock()
        self.agent = AgentService()
        self.approval = ApprovalBroker(self.send)
        self.task = None

    async def send(self, message):
        async with self.send_lock:
            await self.websocket.send_json(message)

    def busy(self):
        return self.task is not None and not self.task.done()

    def start(self, prompt=None, workflow=None):
        if self.busy() or run_lock.locked():
            return False
        self.task = asyncio.create_task(self.run(prompt, workflow))
        return True

    async def run(self, prompt, workflow=None):
        run_id = None
        terminal_state = 'interrupted'
        try:
            async with run_lock:
                if workflow is not None:
                    await self.send({'type':'status','status':'EXECUTING_TOOL'})
                    async for event in run_workflow(registry, workflow, self.approval.request):
                        if event['type'] == 'workflow_started':
                            run_id = event['run_id']
                        app.state.workflow_store.record(event)
                        await self.send(event)
                    return
                if prompt is None:
                    voice_engine.stop()
                    app.state.wakeword.stop()
                    await self.send({"type": "status", "status": "LISTENING"})
                    prompt = await voice_engine.listen(
                        on_partial=lambda text: asyncio.create_task(
                            self.send({"type": "partial_transcription", "text": text})))
                    if prompt:
                        await self.send({"type": "transcription", "text": prompt})
                if prompt:
                    async for event in self.agent.run_task_stream(prompt, self.approval.request):
                        if not (event.get('type') == 'status' and event.get('status') == 'IDLE'):
                            await self.send(event)
        except asyncio.CancelledError:
            terminal_state = 'cancelled'
            voice_engine.stop()
            raise
        except Exception:
            try:
                await self.send({"type": "content", "delta": "Task failed. Check backend logs."})
            except Exception:
                pass
        finally:
            if run_id is not None:
                try:
                    app.state.workflow_store.interrupt(run_id, terminal_state)
                except Exception:
                    pass
            if not self.approval.closed:
                self.task = None
                try:
                    await self.send({"type": "status", "status": "IDLE"})
                except Exception:
                    pass
                app.state.wakeword.start()

    async def cancel(self):
        if self.task is not None:
            was_running = not self.task.done()
            if was_running:
                self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            if was_running:
                self.agent = AgentService()

    async def close(self):
        self.approval.close()
        await self.cancel()
        app.state.wakeword.stop()


async def speech_event(text):
    session = active_session
    if session is not None and not session.approval.closed:
        try:
            await session.send({"type": "speech_start", "text": text})
        except Exception:
            pass


@app.on_event("startup")
async def startup_event():
    if len(settings.JARVIS_ACCESS_TOKEN) < 32:
        raise RuntimeError("Set JARVIS_ACCESS_TOKEN to a random token of at least 32 characters.")
    app.state.workflow_store = WorkflowStore(settings.WORKFLOW_STORE_PATH)
    register_mcp_bridge(registry, settings.MCP_SERVERS_JSON)
    await provider_service.ensure_model_pulled()
    from services.audio_manager import audio_manager
    audio_manager.start()
    voice_engine.on_speech_start = lambda text: asyncio.create_task(speech_event(text))

    async def on_wake():
        if active_session is not None:
            active_session.start()

    app.state.wakeword = WakeWordService(callback=on_wake)


@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(authorize)])
async def chat(request: ChatRequest):
    if active_session is not None or run_lock.locked():
        raise HTTPException(status_code=409, detail="Desktop session or another task is active")
    async with run_lock:
        content = await AgentService().run_task(request.prompt)
        db_service.log_action("text_command", request.prompt, "SUCCESS")
        return ChatResponse(content=content)


@app.get("/logs", dependencies=[Depends(authorize)])
async def get_logs():
    return db_service.get_logs()


@app.post("/voice/speak", dependencies=[Depends(authorize)])
async def speak(request: ChatRequest):
    if active_session is not None or run_lock.locked():
        raise HTTPException(status_code=409, detail="Session busy")
    async with run_lock:
        await voice_engine.speak(request.prompt)
    return {"status": "speaking"}


@app.post("/voice/listen", dependencies=[Depends(authorize)])
async def listen():
    if active_session is not None or run_lock.locked():
        raise HTTPException(status_code=409, detail="Session busy")
    async with run_lock:
        return {"text": await voice_engine.listen()}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global active_session
    if websocket.headers.get("origin") not in ALLOWED_ORIGINS:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    session = None
    try:
        auth = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        if not isinstance(auth, dict) or auth.get("type") != "AUTH" or not token_matches(
                settings.JARVIS_ACCESS_TOKEN, auth.get("token")):
            await websocket.close(code=1008)
            return
        if active_session is not None or run_lock.locked():
            await websocket.close(code=1013)
            return
        session = DesktopSession(websocket)
        active_session = session
        await session.send({"type": "authenticated"})
        app.state.wakeword.start()
        while True:
            request = await websocket.receive_json()
            if not isinstance(request, dict):
                continue
            message_type = request.get("type")
            if message_type == "APPROVAL_DECISION":
                session.approval.resolve(request.get("request_id"), request.get("approved"))
            elif message_type == "CANCEL":
                await session.cancel()
            elif message_type == 'WORKFLOW_LIST':
                await session.send({'type':'workflow_library', **app.state.workflow_store.snapshot()})
            elif message_type == 'WORKFLOW_SAVE':
                try:
                    app.state.workflow_store.save_template(request.get('workflow'))
                    await session.send({'type':'workflow_library', **app.state.workflow_store.snapshot()})
                except (TypeError, ValueError):
                    await session.send({'type':'workflow_error','message':'Invalid template or template limit reached.'})
            elif message_type == 'WORKFLOW_DELETE':
                template_id = request.get('id')
                if isinstance(template_id, str):
                    app.state.workflow_store.delete_template(template_id)
                await session.send({'type':'workflow_library', **app.state.workflow_store.snapshot()})
            elif message_type == "WORKFLOW_START":
                try:
                    workflow = validate_workflow(request.get('workflow'))
                except (TypeError, ValueError):
                    await session.send({'type':'workflow_error','message':'Invalid workflow. Check name, steps and arguments.'})
                    continue
                if not session.start(workflow=workflow):
                    await session.send({'type':'busy'})
            elif message_type == "START_LISTENING":
                if not session.start():
                    await session.send({"type": "busy"})
            elif isinstance(request.get("prompt"), str) and 0 < len(request["prompt"]) <= 16000:
                if not session.start(request["prompt"]):
                    await session.send({"type": "busy"})
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError, RuntimeError):
        pass
    finally:
        if session is not None:
            try:
                await session.close()
            finally:
                if active_session is session:
                    active_session = None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
