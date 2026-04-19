# Usage Guide - Jarvis Desktop Agent

This guide covers how to interact with your Jarvis assistant and utilize its local-first capabilities.

## 1. Getting Started
Ensure the following services are running:
- **Ollama**: Must be active on your system (Required for offline AI).
- **Backend Shell**: Navigate to `services/agent` and run `python main.py`.
- **Frontend App**: Navigate to `apps/desktop` and run `npm run tauri dev`.

*(On the first run, the backend will automatically download necessary base models like Whisper/qwen2.5:3b. This can take several minutes.)*

## 2. Voice Interaction (PTT)
Jarvis uses a **Push-to-Talk (PTT)** model by default to respect privacy and prevent accidental execution:
- **How to use**: Click and hold the large microphone icon in the UI to speak.
- **Visual Feedback**: The icon will pulse while listening.
- **Processing**: Once released, your speech is instantly transcribed.
- **Output**: Jarvis will display the text response and speak it aloud via your default Windows output device.

## 3. Web & Browser Automation
Jarvis runs a dedicated, sandboxed instance of **Playwright Chromuim**. This allows it to physically "see" and navigate the web without impacting your personal default browser's history or cookies.

- **Search Command**: *"Jarvis, lookup the weather in Tokyo for tomorrow."* 
- **Scraping Command**: *"Summarize the front page of Hackernews."*
- **Authentication**: If you need Jarvis to interact with authenticated sites (e.g., your personal GitHub), you can command: *"Open github.com"*. The browser window will appear, allowing you to log in manually. Jarvis stores this session context mapping securely.

## 4. Desktop File Operations
Jarvis is capable of managing your local workspace. By default, it is **heavily restricted** to prevent accidental deletions.

- **Creating Data**: *"Create a file called 'notes.md' in the Documents folder and write a summary of our chat inside."*
- **Reading Data**: *"What does my 'system_specs.txt' say? Read it for me."*

## 🚨 5. Security & Human-In-The-Loop (HITL)
For your protection, Jarvis enforces an **Approval Modal** for sensitive operations. 

- **Auto-Approved**: Read-only actions (searching Google, reading an allowed file, querying the LLM).
- **Requires Approval**: Destructive or interactive actions (modifying files, launching executables, clicking buttons on the web).

When Jarvis attempts to launch `calc.exe`, the UI will freeze and display:
> **Approval Required**
> Tool: `launch_app`
> Arguments: `calc.exe`
> [ APPROVE ]  [ DENY ]

You must click APPROVE for the script to continue.

## ⚙️ 6. Configuration Hooks
Advanced users can customize their experience by modifying `.env` parameters located in `services/agent/.env`:

```env
# Point this to a different machine if you run your AI server remotely!
LOCAL_LLM_URL=http://localhost:11434 

# Paths Jarvis is allowed to modify. Use absolute paths.
APPROVED_FOLDERS=C:/Users/name/Documents,C:/JarvisWorkspace

# Executables Jarvis is allowed to run.
APPROVED_APPS=notepad.exe,calc.exe,chrome.exe
```
