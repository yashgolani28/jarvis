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

The authenticated desktop accepts `{"type":"WORKFLOW_START","workflow":{"name":"System check","steps":[{"tool":"get_system_stats","arguments":{}}]}}`. Plans have at most 12 steps and 64 KiB. Steps execute sequentially via the same dispatcher, including required approvals. A failed step stops the run; completed actions are not rolled back. Events include a run ID, step number, tool, state, elapsed time and bounded result. Run status and step timing are persisted locally; raw results are streamed only. A later step may pass a previous bounded JSON result using an explicit reference such as `{"$step":1,"path":["items",0,"name"]}` as an argument value. Steps are one-indexed; paths contain object keys or nonnegative array indices. Missing, forward, oversized or invalid references stop the workflow before tool execution. Resolved tool arguments go through normal validation and exact user approval; raw outputs are not persisted. Use the desktop Run workflow editor to submit a plan.

## Workflow library

Authenticated desktop requests `WORKFLOW_LIST` for recent run metadata and saved templates; `WORKFLOW_SAVE` with a validated `workflow` creates a template; `WORKFLOW_DELETE` with its `id` removes it. The local database is `workflow_state/workflows.sqlite3` by default. Up to 100 runs and 50 templates are retained. Templates store the arguments you deliberately save, so do not save secrets. Interrupted runs are marked on startup and are never replayed automatically.


Workflow steps may include `"when": {"ref": {"$step": 1, "path": ["ready"]}, "equals": true}`.
The condition must reference an earlier step and compare against a JSON scalar (type-sensitive equality). A false condition emits a skipped step without invoking tools or requesting approval. Missing references fail the workflow; skipped steps have no referenceable output and do not count as completed. Matching conditions still follow the usual tool approval policy.

Optional per-step `timeout_seconds` (0.01 to 120) applies to the awaited tool call, after approval. Timeout stops the workflow and requests cooperative cancellation; it cannot undo external side effects or guarantee cancellation of blocking tools. No automatic retry is performed.

The workflow audit store rejects late step or finish events after cancellation or interruption and does not regress a terminal step to running. This protects persisted history, not external tool side effects.

Workflow execution preflights every tool name before invoking any step. An unknown tool anywhere in a plan fails the run with zero completed steps, including conditionally skipped steps.
