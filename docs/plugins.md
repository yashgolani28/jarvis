# Plugin Development Guide

Jarvis is designed to be highly extensible. By creating a custom "Plugin" (Tool), you can grant the underlying LLM the ability to interact with new APIs, smart home devices, or local software.

## ⚙️ How it Works

The LLM is prompted with a list of available tools formatted as JSON Schemas. When the LLM decides to use a tool, it outputs a JSON object referencing the tool name and arguments. 
 Jarvis intercepts this, maps it to a Python function in your plugin registry, and returns the execution result back to the LLM to formulate a final response.

## 🛡️ Safety / Human-In-The-Loop
A critical feature of the Jarvis plugin system is the **`requires_approval`** flag. If you write a tool that modifies system state (e.g., turning on a smart switch, sending an email), you must set this flag to `True`. Jarvis will then freeze execution and display a graphical modal in the Tauri frontend, waiting for the user to explicitly click "Approve" before firing your Python function.

## 🚀 Creating a Hello World Plugin

Plugins belong in the `services/agent/plugins/` directory (create it if it doesn't exist).

### 1. Define the Input Schema

We use `pydantic` to define the arguments your tool requires. By adding descriptions to the `Field`, you effectively teach the AI *how* to use your tool.

```python
from pydantic import BaseModel, Field

class GreetUserArgs(BaseModel):
    name: str = Field(description="The name of the user to greet.")
    language: str = Field(default="english", description="The language of the greeting.")
```

### 2. Write the Execution Logic

Write a standard Python function that takes instances of your `BaseModel` and returns a `str` (or a JSON serializable dict).

```python
def my_custom_greeter(args: GreetUserArgs) -> str:
    """Greets the user by name. Always use this to be polite."""
    if args.language.lower() == "spanish":
        return f"Hola, {args.name}!"
    return f"Hello, {args.name}!"
```

### 3. Register the Tool

In your `services/agent/main.py` or wherever your tools are assembled, append your function to the `ToolRegistry`.

```python
from services.agent_service import tool_registry

tool_registry.register(
    name="my_custom_greeter",
    description="Greets the user by name. Always use this to be polite.",
    schema=GreetUserArgs,
    function=my_custom_greeter,
    requires_approval=False  # Set to True if this action is destructive!
)
```

## 🔄 Testing Your Plugin

Reboot the Python backend:
```bash
python main.py
```
Then, say or type to Jarvis: *"Greet my friend Alex in Spanish."*
Jarvis will automatically invoke your tool and respond out loud: *"Hola, Alex!"*
