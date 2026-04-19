# Backend Services Guide (`services/agent/services`)

The Python backend is broken down into modular services, each responsible for a distinct domain of the Jarvis assistant. This loosely-coupled design ensures easy testing and modification.

## 🧠 Cognitive Services

### `agent_service.py`
The absolute core of Jarvis.
- Generates system prompts consisting of current time, basic user info, and short-term memory.
- Parses user intents and forwards requests to the Local LLM.
- Analyzes the LLM's JSON outputs to determine whether standard conversational text should be returned, or if a tool sequence needs to be invoked.

### `provider_service.py`
The abstraction layer for Large Language Models.
- Handles API formatting for Ollama/OpenAI.
- By default, it auto-pulls the `qwen2.5:3b` model locally to ensure the user has a capable, fast model out of the box without needing to manage Docker commands manually.

### `memory_service.py`
Handles context retention.
- Maintains a rolling window of recent conversational history.
- *(Roadmap)* Will handle RAG (Retrieval-Augmented Generation) using local vector embeddings.

---

## 🎙️ Audio & Voice Services

### `voice_engine.py` & `voice_service.py`
Manages Text-to-Speech (TTS) and Speech-to-Text (STT).
- Captures microphone streams.
- Relies on local whisper/vosk models to quickly transcribe audio into text strings.
- Uses Windows Speech APIs to respond aloud to the user.

### `audio_manager.py`
Handles device-level routing and state locks. Keeps track of whether the microphone is currently engaged by the Wake Word or actively listening to a command.

### `wakeword_service.py`
Constantly runs a low-latency, offline wake word detector (e.g., listening for "Hey Jarvis"). When triggered, it forces `main.py` into the `process_voice_command` async loop.

---

## 🌐 Extrinsic Services

### `browser_service.py`
Leverages Microsoft Playwright.
- Can spin up a headless or headful Chrome instance.
- Used by the Agent to search Google, scrape documentation, or even interact with complex web-apps via DOM element clicking and typing.

### `db_service.py`
Audit logging and history.
- Uses SQLModel (wrapper around SQLAlchemy) to persist actions.
- Any time Jarvis writes a file or launches an app, `db_service` logs the exact arguments and timestamp.

### `ui_service.py`
A helper that bridges backend states directly to the React application via specialized WebSocket broadcasts (e.g., triggering loading spinners or animations).
