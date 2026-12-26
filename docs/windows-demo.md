# Windows setup and demo verification

The desktop installer workflow targets an unsigned Windows NSIS frontend installer. It does **not** embed Python, Ollama, model weights or the backend. It is not yet a complete distribution or a verified release. Download the artifact from a successful CI run only; verify its origin and do not bypass operating-system warnings.

## Local setup

Install Python 3.11, Ollama and the prerequisites for Windows audio. From the repository root, run `scripts/Setup-Backend.ps1` in PowerShell. It creates a virtual environment, installs dependencies and creates a random local token only if no .env exists. It does not modify system execution policy or overwrite configuration. Review dependencies and local paths first.

Start Ollama, pull the configured model, and run `services/agent/.venv/Scripts/python.exe main.py` from the agent directory. Use the token in your local .env to connect via the desktop.

To test MCP, follow [optional integrations](mcp-and-models.md) and opt into the included arithmetic demo.

## Demo recording checklist

1. Launch desktop, authenticate locally (do not show token).
2. Run the default system-check workflow.
3. Create and save a synthetic template, reload it, run it again and show its recorded state/timing.
4. Run the optional MCP arithmetic demo and inspect the exact approval arguments before approving.
5. Repeat the request, deny approval, and show that the tool did not execute.
6. Demonstrate cancellation while waiting for approval.
7. Restart the backend and show preserved workflow history.
8. Explain the local model fallback policy and report the [synthetic benchmark](benchmark.md) accurately.

Record with temporary files and synthetic data. This is the demo plan, not an already recorded video. Windows native, microphone, browser and real-model checks must pass before a public release.
