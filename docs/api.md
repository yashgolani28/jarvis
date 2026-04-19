# REST & WebSocket API Reference

The Jarvis backend exposes functionality via a FastAPI web server running on `localhost:8000`.

## 📡 REST Endpoints

### `POST /chat`
Submits a raw text prompt to the Jarvis Agent.

**Request Body:**
```json
{
  "prompt": "Create a file named hello.txt in Documents."
}
```

**Response:** HTTP 200
```json
{
  "content": "I have created the file successfully."
}
```

### `GET /logs`
Retrieves the SQLite audit history of all tool executions.

**Response:** HTTP 200
```json
[
  {
    "id": 1,
    "timestamp": "2026-04-19T10:00:00Z",
    "action": "write_file",
    "details": "c:/users/acer/documents/hello.txt",
    "status": "APPROVED"
  }
]
```

### `POST /voice/speak`
Directly forces the system Text-to-Speech to utter a phrase.

**Request Body:**
```json
{
  "prompt": "Hello world!"
}
```

---

## 🔌 WebSocket Schema (`ws://localhost:8000/ws`)

Most interaction via the UI is handled asynchronously over WebSockets to provide ultra-low latency streaming.

### Client -> Server Messages

**Start Listening to Mic:**
```json
{
  "type": "START_LISTENING"
}
```

**Submit Text Command (Streamed response):**
```json
{
  "type": "text",
  "prompt": "What's the weather?"
}
```

### Server -> Client Messages

**System State Updates:**
```json
{
  "type": "status",
  "status": "LISTENING" // or IDLE, COMPUTING
}
```

**Speech-to-Text Streaming:**
```json
{
  "type": "partial_transcription",
  "text": "What is the weathe..."
}
```

**Final STT String:**
```json
{
  "type": "transcription",
  "text": "What is the weather?"
}
```

**LLM Response streaming:**
```json
{
  "type": "token",
  "text": "The "
}
```

**Wait for Human Approval:**
Dispatched when a critical tool (like opening an app or writing code) is triggered. The client must reply via a specific route before execution resumes.
```json
{
  "type": "requires_approval",
  "tool_name": "launch_app",
  "details": "powershell.exe"
}
```
