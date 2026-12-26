<div align="center">
  <img src="./docs/assets/banner.png" alt="Jarvis Banner" width="100%">

  <h1>Jarvis Desktop Agent</h1>
  <p><strong>A secure, local-first, AI-powered desktop assistant built for Windows.</strong></p>

  <p>
    <a href="https://github.com/Tauri-Apps/tauri"><img src="https://img.shields.io/badge/Tauri-v2.0-FFC131?logo=tauri&logoColor=white" alt="Tauri"></a>
    <a href="https://reactjs.org/"><img src="https://img.shields.io/badge/React-18.x-61DAFB?logo=react&logoColor=white" alt="React"></a>
    <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white" alt="Python"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License"></a>
  </p>
</div>

---

## ⚡ Overview

Jarvis is a next-generation desktop assistant that brings the power of Agentic AI directly to your local machine. Unlike cloud-first solutions, Jarvis prioritizes your privacy by keeping context, memory, and actions securely sandbox-gated on your device.

With a seamless **Push-to-Talk (PTT)** interface, smart **Browser Automation**, and an expansive **Plugin Architecture**, Jarvis combines an assistant with desktop automation tools.

## ✨ Key Features

- 🎙️ **Voice & Text Input**: Instant, push-to-talk interactions backed by high-speed local/cloud Speech-to-Text.
- 🌐 **Deep Web Automation**: Integrated Playwright engine allowing Jarvis to securely navigate, scrape, and interact with the web on your behalf.
- 🛡️ **Safety First Architecture**: Granular permission manager. Approval-required tools wait for one-time confirmation from the authenticated desktop; non-interactive calls fail closed.
- 🧠 **Local Intelligence**: Direct integration with local LLMs via Ollama, keeping your sensitive data off the cloud.
- 🧩 **Extensible Plugin System**: Easily create and hook into custom tools using our simple Python registry.
- 🎨 **Premium Aesthetic**: A sleek, futuristic dark-mode UI inspired by sci-fi aesthetics, built with React and Tailwind/Vite.

---

## 🏗️ Architecture

Jarvis is designed as a decoupled, microservice-inspired monorepo. The Rust/Tauri frontend provides a lightning-fast, OS-native window, while the Python FastAPI backend manages the complex orchestration of AI, browsing, and file operations.

```mermaid
graph TD
    %% Styling
    classDef frontend fill:#1E293B,stroke:#0EA5E9,stroke-width:2px,color:#fff;
    classDef backend fill:#0F172A,stroke:#10B981,stroke-width:2px,color:#fff;
    classDef user fill:#334155,stroke:#94A3B8,stroke-width:2px,color:#fff;
    classDef ai fill:#312E81,stroke:#6366F1,stroke-width:2px,color:#38BDF8;

    User([User Input]):::user --> |Voice / Text| Tauri[Tauri Desktop Shell]:::frontend
    
    subgraph FastAPI Backend
        direction TB
        Agent[Agent Service]:::backend
        V[Voice Service]:::backend
        B[Browser Service]:::backend
        P[Permission Manager]:::backend
    end
    
    Tauri <--> |WebSockets / REST| Agent
    Agent --> |Audio stream| V
    Agent <--> |Prompts / Tools| LocalLLM[(Local LLM - Ollama)]:::ai
    Agent --> B
    Agent --> |Validates actions| P
    P -.-> |Requires Approval| Tauri
```

---

## 🚀 Getting Started

Jarvis is designed for **Windows** and requires a few prerequisites to run locally.

### Prerequisites

- **Node.js** (v18+)
- **Python** (3.9+)
- **Rust (Cargo)** - Required for Tauri compilation.
- **Google Chrome** - Required for DOM automation.
- **Ollama** - (Optional but recommended) for local AI inference.

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yashgolani28/jarvis.git
   cd jarvis
   ```

2. **Backend Setup**
   ```bash
   cd services/agent
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   playwright install chromium
   
   # Generate a random token and set JARVIS_ACCESS_TOKEN in services/agent/.env
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   # Start the backend after saving the token
   python main.py
   ```

3. **Frontend Setup**
   Open a new terminal window:
   ```bash
   cd apps/desktop
   npm install
   
   # Start the UI
   npm run tauri dev
   ```

   Enter the same local access token when the desktop prompts for it. Do not commit the token.

---

## 🧩 Plugin System (Extend Jarvis)

Jarvis is built to grow with you. The backend utilizes a dynamic tool registry, making it incredibly simple to add new functions.

**1. Create your tool:**
```python
# services/agent/tools/example.py
from pydantic import BaseModel
from core.tool_registry import registry

class AddArgs(BaseModel):
    left: float
    right: float

@registry.register(name="add_numbers", description="Add two numbers",
                   parameters=AddArgs)
async def add_numbers(args: AddArgs):
    return {"result": args.left + args.right}
```

**2. Register it:**
Import the tool module during agent startup. For actions that modify state, set `require_approval=True`; those calls require one-time desktop approval. 

See the **[Plugin Development Guide](./docs/plugins.md)** for detailed instructions.

---

## Development status

This is an experimental desktop agent, not a hardened security sandbox. Use a disposable browser profile, avoid sensitive accounts, and run the backend locally. Approval-required tools fail closed outside an authenticated desktop session. Do not expose the API to the network.

## 📚 Documentation Map

Dive deeper into the inner workings of Jarvis:

- 🏛️ **[Architecture Overview](./docs/architecture.md)**
- ⚙️ **[Backend Services](./docs/services.md)**
- 🖥️ **[Frontend & UI](./docs/frontend.md)**
- 🔌 **[API Reference](./docs/api.md)**
- 📖 **[User Guide & Saftey Gates](./docs/usage.md)**
- 📦 **[Plugin Development](./docs/plugins.md)**

---

## 📄 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

---
<div align="center">
  <p><i>"At your service."</i></p>
</div>

## Workflow library and model integrations

Save reusable workflow templates, inspect recent runs, and configure opt-in local MCP tools or Ollama model fallback. See [optional integrations](docs/mcp-and-models.md) and the [local API reference](docs/api.md).

For Windows packaging and local backend setup, see [Windows setup and demo verification](docs/windows-demo.md). For a reproducible orchestration microbenchmark, see [Benchmark](docs/benchmark.md).
