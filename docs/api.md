# Local API

The backend binds to loopback by default. Set `JARVIS_ACCESS_TOKEN` in the backend environment to a random value of at least 32 characters (never commit it). The desktop must authenticate. One desktop connection is supported; browser profiles and persistent local memory remain shared by design for now.

## REST

Send `Authorization: Bearer <token>` to `POST /chat`, `GET /logs`, `POST /voice/speak` or `POST /voice/listen`. Chat and speech operations reject concurrent desktop sessions. Approval-required tools cannot execute through REST.

## Desktop WebSocket

Connect to `ws://127.0.0.1:8000/ws` from an allowed Tauri or Vite origin. First send:

```json
{"type":"AUTH","token":"<local access token>"}
```

After receiving `{"type":"authenticated"}`, submit `{"prompt":"your request"}`, `{"type":"START_LISTENING"}`, or `{"type":"CANCEL"}`.

The server streams `status`, `content`, `speech_start`, `transcription` and `partial_transcription` events. For approval-required tools it sends:

```json
{"type":"approval_requested","request_id":"opaque ID","tool_name":"write_file","arguments":{"path":"approved path","content":"reviewed text"}}
```

After the user reviews that exact action, respond on the same connection:

```json
{"type":"APPROVAL_DECISION","request_id":"opaque ID","approved":false}
```

The ID expires after 60 seconds and can be resolved only once. A denial, disconnect, timeout or cancellation prevents execution. An `approval_closed` event dismisses the modal. Cancel stops the active task and resets the session's in-memory conversation; effects already executed are not undone. No approval is inferred from model text.

This is a local prototype, not a multi-tenant service or OS sandbox. Full Windows/Tauri integration and packaging verification are still required.

## Deterministic workflows

The authenticated desktop accepts `{"type":"WORKFLOW_START","workflow":{"name":"System check","steps":[{"tool":"get_system_stats","arguments":{}}]}}`. Plans have at most 12 steps and 64 KiB. Steps execute sequentially via the same dispatcher, including required approvals. A failed step stops the run; completed actions are not rolled back. Events include a run ID, step number, tool, state, elapsed time and bounded result. Results currently stream to the desktop without durable run storage or argument interpolation. Use the desktop Run workflow editor to submit a plan.
