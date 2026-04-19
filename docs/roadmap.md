# Roadmap - Jarvis Desktop Agent

## Phase 1: Core Foundation (Current)
- [x] Monorepo scaffolding (Tauri + React + FastAPI).
- [x] Text and Voice (PTT) command pipeline.
- [x] Core toolset: Web search, navigation, file management, app launching.
- [x] Safety gates: Permission manager and Approval modals.
- [x] Audit logging in SQLite.

## Phase 2: Enhanced Web & Memory
- [ ] **Authenticated Browser Sessions**: Helper for users to log in manually so Jarvis can act in-session.
- [ ] **Richer Personal Memory**: Implement vector-based long-term memory for previous conversations.
- [ ] **Tab Control**: Tool for switching, closing, and grouping Chrome tabs.
- [ ] **Wake Word**: Optional ALWAYS-ON listener (Local-first).

## Phase 3: Desktop Awareness
- [ ] **UI Automation Layer**: Clicking and typing in non-browser Windows apps using `pywinauto`.
- [ ] **Screen Understanding**: Screenshot analysis for visual task execution.
- [ ] **System Search**: Integration with Windows Indexing for fast file lookups.

## Phase 4: Advanced Integration
- [ ] **Workflow Macros**: Ability to record and repeat multi-step tasks.
- [ ] **Email Drafting**: Dedicated tools for Outlook/Gmail (via browser).
- [ ] **Companion App**: Remote monitoring or simple command sending from a mobile device.
