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
- [ ] Measure tool reliability, latency and failure handling on synthetic workflows.

## 2.0 agent workflows

- [x] Bounded sequential workflow plans with observable step state, duration and result.
- [ ] Add typed bindings between step outputs and inputs, workflow templates and persistence.
- [ ] Durable run records, retries and cancellation.
- [ ] MCP adapter with per-tool permissions.
- [ ] Local and cloud model routing with explicit data-sharing choices.
- [ ] Retrieval evaluation for assistant memory.
- [ ] Packaged demo release with documented limitations.

## Release gates

Publish only after the automated tests, approval flow, desktop/backend integration tests, local data handling review and reproducible demo pass. Report actual benchmark outcomes, not target numbers.
