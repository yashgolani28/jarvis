# Security & Permissions - Jarvis Desktop Agent

Safety is a core design requirement. The following mechanisms protect the user's system:

## 1. Approval Gates
- **Sensitive Tools**: Tools like `write_file`, `open_app`, and `append_file` are marked with `require_approval: True` in the `ToolRegistry`.
- **User Confirmation**: The `AgentService` pauses execution when a sensitive tool is called and prompts the user via a high-priority modal.
- **Explicit Deny**: Users can reject any action, which the agent treats as a tool failure, allowing it to adapt or stop.

## 2. Directory Allowlist
- **Scope Restriction**: The `PermissionManager` enforces a strict allowlist from the configuration.
- **Path Normalization**: All paths are converted to absolute, lowercase canonical forms to prevent directory traversal attacks (e.g., `..\..\Windows`).
- **Default Deny**: Any path outside the specifically defined folders is blocked by default.

## 3. Application Launching
- **Fixed List**: Only applications specifically named in `settings.APPROVED_APPS` (e.g., `chrome.exe`, `notepad.exe`) can be started.
- **No Direct Shell**: The agent does not have access to an unrestricted shell (cmd/powershell). It uses `subprocess.Popen` with specific commands.

## 4. Audit Trail
- **SQLite Logging**: Every tool call, prompt, and system response is logged with a timestamp in `jarvis.db`.
- **Audit Detail**: Logs include the exact arguments used and the execution status.

## 5. Browser Isolation
- **Automation Profile**: Playwright is configured to use a dedicated automation session, preventing accidental access to personal browser data unless explicitly controlled by the user.
