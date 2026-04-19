from pydantic import BaseModel, Field
from core.tool_registry import registry
from core.permission_manager import permission_manager
import subprocess
import os
import psutil
import pyautogui

class AppArgs(BaseModel):
    app_name: str = Field(..., description="The name or path of the application to open.")

class ConfirmationArgs(BaseModel):
    message: str = Field(..., description="The message to show for confirmation.")

@registry.register(
    name="open_app",
    description="Open an approved desktop application.",
    parameters=AppArgs,
    require_approval=True
)
async def open_app(args: AppArgs):
    if not permission_manager.is_app_approved(args.app_name):
        return {"error": f"Application '{args.app_name}' is not in the approved list."}
    
    try:
        subprocess.Popen(f"start {args.app_name}", shell=True)
        return {"status": "success", "app_name": args.app_name}
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="ask_for_confirmation",
    description="Ask the user for explicit confirmation before proceeding.",
    parameters=ConfirmationArgs,
    require_approval=True
)
async def ask_for_confirmation(args: ConfirmationArgs):
    return {"status": "confirmed", "message": args.message}

class NoArgs(BaseModel):
    pass

@registry.register(
    name="get_active_window",
    description="Get approximate info about the current active window.",
    parameters=NoArgs
)
async def get_active_window(args: NoArgs):
    try:
        # Simple placeholder for active window using pyautogui
        return {"window_title": "Active Window Metadata Placeholder", "current_mouse": str(pyautogui.position())}
    except:
        return {"window_title": "Unknown"}

@registry.register(
    name="list_running_apps",
    description="List currently running processes and their window titles.",
    parameters=NoArgs
)
async def list_running_apps(args: NoArgs):
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'username']):
            try:
                # We only want apps that might have a UI or are relevant
                if proc.info['name'].endswith('.exe') or proc.info['name'] in ['python', 'node']:
                    processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return {"processes": processes[:30]} # Limit to 30 for brevity
    except Exception as e:
        return {"error": str(e)}

class TerminateArgs(BaseModel):
    pid: int = Field(..., description="The PID of the process to terminate.")

@registry.register(
    name="terminate_app",
    description="Terminate a running process by its PID.",
    parameters=TerminateArgs,
    require_approval=True
)
async def terminate_app(args: TerminateArgs):
    try:
        proc = psutil.Process(args.pid)
        proc.terminate()
        return {"status": "success", "pid": args.pid, "name": proc.name()}
    except Exception as e:
        return {"error": str(e)}

class PressKeysArgs(BaseModel):
    keys: str = Field(..., description="The key or combination to press (e.g. 'alt', 'tab'). Use '+' for combos like 'ctrl+c'.")

@registry.register(
    name="global_press_keys",
    description="Press a global keyboard key or combination.",
    parameters=PressKeysArgs,
    require_approval=True
)
async def global_press_keys(args: PressKeysArgs):
    try:
        if '+' in args.keys:
            keys = args.keys.split('+')
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(args.keys)
        return {"status": "success", "pressed": args.keys}
    except Exception as e:
        return {"error": str(e)}

class TypeTextArgs(BaseModel):
    text: str = Field(..., description="The text to type globally.")

@registry.register(
    name="global_type_text",
    description="Type text into the currently focused window.",
    parameters=TypeTextArgs,
    require_approval=True
)
async def global_type_text(args: TypeTextArgs):
    try:
        pyautogui.write(args.text, interval=0.01)
        return {"status": "success", "typed_length": len(args.text)}
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="get_system_stats",
    description="Get CPU, Memory and Disk usage statistics.",
    parameters=NoArgs
)
async def get_system_stats(args: NoArgs):
    try:
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage('/').percent
        }
    except Exception as e:
        return {"error": str(e)}
