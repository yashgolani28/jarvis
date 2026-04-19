# Architecture & Overview

Jarvis Desktop Agent follows a strict **monorepo** structure designed for safe, local-first execution of desktop and web automation tasks. We enforce a strong decoupling between the OS-level Window (Tauri) and the Cognitive Engine (FastAPI).

## Core Principles
1. **Local First**: AI models and databases run on your hardware.
2. **Sandbox by Default**: File operations are restricted. Executables are blocked unless explicitly allowed.
3. **Decoupled Shell**: The frontend is a dumb terminal; it simply relays user intents and renders AI responses.

---

## High-Level Topology

```mermaid
graph TD
    %% Styling
    classDef tauri fill:#1E293B,stroke:#0EA5E9,stroke-width:2px,color:#fff;
    classDef react fill:#0F172A,stroke:#61DAFB,stroke-width:2px,color:#fff;
    classDef python fill:#111827,stroke:#10B981,stroke-width:2px,color:#fff;
    classDef external fill:#312E81,stroke:#6366F1,stroke-width:2px,color:#38BDF8;

    subgraph OS Layer
        TauriShell[Tauri Shell & System Tray]:::tauri
    end

    subgraph Frontend "Vite + React (apps/desktop)"
        ReactApp[React SPA]:::react
    end

    subgraph Backend "FastAPI (services/agent)"
        Orchestrator[Agent Service]:::python
        Playwright[Browser Automation]:::python
        SQLite[(Local SQLite DB)]:::python
    end

    subgraph Hardware/Network Layer
        Ollama[Ollama Local LLM]:::external
    end

    User([User]) --> |Interacts| ReactApp
    ReactApp -.-> |Hosted in| TauriShell
    ReactApp <--> |WebSockets| Orchestrator
    Orchestrator <--> |Prompts| Ollama
    Orchestrator --> |Controls| Playwright
    Orchestrator <--> |Reads/Writes| SQLite
```

## Detailed Component Breakdown

### 1. Tauri Desktop Shell (`apps/desktop`)
- **Role**: Provides the OS-native window frame and deep system integration (e.g., global hotkeys, system tray).
- **Security Scope**: Acts as the boundary between the internal app state and the host Windows OS.

### 2. React UI (`apps/desktop/src`)
- **Role**: Handles user interaction (Push-to-Talk button, chat history rendering, modal popups).
- **Communication**: Uses traditional REST calls for configuration and persistent WebSockets for real-time transcription and generative AI token streaming.

### 3. Agent Service (`services/agent/main.py`)
- **Role**: The core cognitive loop.
- **Workflow**:
  1. Accepts user intent (Text or STT via WebSocket).
  2. Injects system prompt + current memory + tool schemas.
  3. Sends request to local LLM via `provider_service.py`.
  4. Parses LLM response. If a tool call is detected, it triggers the `PermissionManager`.

### 4. Permission & Tool Registry
- **Role**: The Gatekeeper.
- **Workflow**: If the LLM requests a tool execution (e.g., `write_file(path="..."`), the request is paused. A WebSocket message `requires_approval` is sent to the React UI. Once the user clicks "Approve", the tool executes and the result is fed back into the LLM loop.

## WebSocket Protocol

To ensure a snappy, highly-responsive application, the majority of the Agent's interactions happen over WebSockets:

- `START_LISTENING`: Client tells server to activate the microphone.
- `partial_transcription`: Server streams words as the user speaks.
- `token`: Server streams LLM response chunks back to the client.
- `requires_approval`: Server pauses and waits for user confirmation on a sensitive action.
