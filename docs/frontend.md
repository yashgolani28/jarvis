# Frontend Integration Guide (`apps/desktop`)

The frontend of Jarvis uses **Tauri** (Rust) as the native OS binding shell and **React + Vite** for the UI rendering.

## 🛠 Directory Structure
- `src-tauri/`: Contains the Rust entry points, OS-level window configuration (transparency, decoration), and global hotkey bindings.
- `src/`: The standard React app root.
- `src/components/`: Reusable UI components.
- `src/styles/`: Global CSS styling (Tailwind is integrated here if applicable, or generic CSS utility classes).

## 🪟 The Window Setup (`src-tauri/tauri.conf.json`)
The application is configured to be a frameless window. We rely on a custom React component (`TitleBar.tsx`) to handle moving, minimizing, and closing the app.

- **Always on Top**: By default, Jarvis can be toggled to float above other windows to allow side-by-side work.
- **IPC (Inter-Process Communication)**: We use `@tauri-apps/api/core` inside React to execute core OS commands (e.g., exiting the app entirely, minimizing to tray).

## ⚛ React Architecture

### `App.tsx` (Main Render Loop)
The top-level component manages the WebSocket connection to the Python backend.

**State Management**:
- `chatHistory`: Array of Objects (`{role: 'user'|'assistant', text: string}`).
- `isListening`: Boolean toggling the UI state of the Push-to-Talk button.
- `approvalRequest`: If the backend needs permission, this state triggers the `PermissionModal`.

### `components/TitleBar.tsx`
Handles the window dragging functionality. This is crucial since we've disabled the default Windows title bar for aesthetic reasons.

### `components/Chat.tsx`
Renders the `chatHistory`. Uses libraries like `react-markdown` to render formatted syntax and tables passed down from the Agent LLM.

### `components/Input.tsx`
Provides a text alternative to voice. Submitting the form fires a REST `POST /chat` to the backend.

## 🔗 How it connects to Python

1. Jarvis opens.
2. `App.tsx` establishes a WebSocket `ws://localhost:8000/ws`.
3. When the user hits the mic icon, React sends a JSON string: `{"type": "START_LISTENING"}` down the socket.
4. Python's `process_voice_command` takes over, locking the backend audio stream.
5. Python sends `{"type": "partial_transcription", "text": "Open Chrome"}`. React updates the UI instantly.
6. The Agent computes, and streams tokens back: `{"type": "token", "text": "Opening"}`. React appends this to the latest assistant chat bubble.
