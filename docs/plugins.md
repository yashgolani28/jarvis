# Plugin development

Tools register a Pydantic input schema and an async Python handler. The dispatcher validates model-generated arguments and rejects unknown tools.

```python
from pydantic import BaseModel
from core.tool_registry import registry

class GreetArgs(BaseModel):
    name: str

@registry.register(name="greet", description="Greet a person",
                   parameters=GreetArgs)
async def greet(args: GreetArgs):
    return {"message": f"Hello, {args.name}!"}
```

Import the module from the agent service so registration happens on startup.

## Approval policy

Set `require_approval=True` for any tool that changes external or local state. The authenticated desktop sends a one-time decision for the exact validated arguments. If approval is denied, expires, is cancelled, or no interactive connection is available, the dispatcher fails closed. Never treat an LLM message as approval.

Keep argument schemas narrow, use allowlists and validated paths, and avoid shell execution or arbitrary evaluation. A path containment check is not an OS sandbox.

## Tests

Run the dependency-free policy tests from the repository root:

```bash
python -m unittest discover -s tests -p "test_execution_policy.py"
```
