# Jarvis delivery roadmap

## 2.0 reliability foundation (in progress)

- [x] Bound the model tool-call loop.
- [x] Reject approval-required operations until interactive approval is implemented.
- [x] Resolve and validate approved filesystem boundaries.
- [x] Ignore runtime data and default the direct backend entry point to loopback.
- [x] Add local token authentication and explicit desktop origin checks (Windows verification pending).
- [x] Add approval request IDs, argument binding, expiry, one-time decisions and UI (Windows verification pending).
- [x] Scope chat history to the authenticated desktop connection.
- [ ] Isolate browser profiles and persistent memory; one local authenticated desktop session is supported.
- [ ] Establish reproducible Windows installation and test matrix.
- [x] Reproducible synthetic workflow orchestration benchmark.
- [ ] Measure real-model and real-tool accuracy and latency.

## 2.0 agent workflows

- [x] Bounded sequential workflow plans with observable step state, duration and result.
- [x] Saved workflow templates and local status/timing history.
- [ ] Add typed bindings between step outputs and inputs.
- [x] Durable run records and cancellation/interruption states.
- [ ] Explicit retry policy and idempotency controls.
- [x] Opt-in local stdio MCP bridge with a tool allowlist and approval requirement.
- [x] Same-provider Ollama model fallback before output; no automatic cloud transfer.
- [ ] Explicit cloud provider routing and data-sharing controls.
- [ ] Retrieval evaluation for assistant memory.
- [x] Windows desktop-only installer CI and backend setup script.
- [ ] Verify native installer, backend dependencies and demo recording before release.

## Release gates

Publish only after the automated tests, approval flow, desktop/backend integration tests, local data handling review and reproducible demo pass. Report actual benchmark outcomes, not target numbers.
