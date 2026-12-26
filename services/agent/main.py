import asyncio
import os
import json
from dotenv import load_dotenv

os.environ["HF_HUB_OFFLINE"] = "0"

load_dotenv()

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from core.config import settings
from services.agent_service import agent_service
from services.db_service import db_service
from services.voice_engine import voice_engine
from services.wakeword_service import WakeWordService
from services.provider_service import provider_service

active_connections: List[WebSocket] = []

async def broadcast(message: dict):
    for connection in active_connections[:]:
        try:
            await connection.send_json(message)
        except Exception:
            if connection in active_connections:
                active_connections.remove(connection)

async def process_voice_command():
    # Cancel existing task if any
    if hasattr(app.state, 'active_task') and app.state.active_task:
        app.state.active_task.cancel()
        try:
            await app.state.active_task
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"Error cancelling task: {e}")
    
    app.state.active_task = asyncio.current_task()
    
    # Stop current speech
    voice_engine.stop()

    # Stop wake word listener to avoid self-triggering and free mic
    if hasattr(app.state, 'wakeword'):
        app.state.wakeword.stop()
    
    try:
        await broadcast({"type": "status", "status": "LISTENING"})
        
        async def handle_partial(text):
            await broadcast({"type": "partial_transcription", "text": text})

        # Listen for user input
        text = await voice_engine.listen(on_partial=lambda t: asyncio.create_task(handle_partial(t)))
        
        # KEY CHANGE: Restart wake word listener AS SOON AS user finishes speaking
        # This allows interruption during Jarvis's response phase.
        if hasattr(app.state, 'wakeword'):
            app.state.wakeword.start()
            
        if text:
            await broadcast({"type": "transcription", "text": text})
            async for chunk in agent_service.run_task_stream(text):
                await broadcast(chunk)
        else:
            await broadcast({"type": "status", "status": "IDLE"})
    except asyncio.CancelledError:
        print("Voice command process cancelled.")
        voice_engine.stop()
        raise
    except Exception as e:
        print(f"Error in process_voice_command: {e}")
        await broadcast({"type": "status", "status": "IDLE", "error": str(e)})
    finally:
        # Clean up active task reference
        if hasattr(app.state, 'active_task') and app.state.active_task == asyncio.current_task():
            app.state.active_task = None
        
        # Ensure wake word is running if we aren't listening and no other task took over
        if hasattr(app.state, 'wakeword') and not getattr(app.state, 'active_task', None):
            app.state.wakeword.start()

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    prompt: str

class ChatResponse(BaseModel):
    content: str

@app.on_event("startup")
async def startup_event():
    await provider_service.ensure_model_pulled()
    
    # Start persistent audio recording
    from services.audio_manager import audio_manager
    audio_manager.start()
    
    async def on_wake():
        print("Wake word detected! Starting voice command process...")
        asyncio.create_task(process_voice_command())
    
    app.state.active_task = None
    voice_engine.on_speech_start = lambda text: asyncio.create_task(broadcast({"type": "speech_start", "text": text}))
    
    ww_service = WakeWordService(callback=on_wake)

    ww_service.start()
    app.state.wakeword = ww_service

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        content = await agent_service.run_task(request.prompt)
        db_service.log_action("text_command", request.prompt, "SUCCESS")
        return ChatResponse(content=content)
    except Exception as e:
        db_service.log_action("text_command", request.prompt, f"FAILED: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs")
async def get_logs():
    return db_service.get_logs()

@app.post("/voice/speak")
async def speak(request: ChatRequest):
    await voice_engine.speak(request.prompt)
    return {"status": "speaking"}

@app.post("/voice/listen")
async def listen():
    text = await voice_engine.listen()
    return {"text": text}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)
            
            if request.get("type") == "START_LISTENING":
                asyncio.create_task(process_voice_command())
                continue
                
            prompt = request.get("prompt", "")
            if prompt:
                async for chunk in agent_service.run_task_stream(prompt):
                    await websocket.send_json(chunk)
    except WebSocketDisconnect:
        if websocket in active_connections:
            active_connections.remove(websocket)
    except Exception as e:
        print(f"WS Error: {e}")
        if websocket in active_connections:
            active_connections.remove(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
