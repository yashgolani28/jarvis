from typing import Callable, Dict, Any, List, Optional, Type
from pydantic import BaseModel, Field
import inspect

class ToolMetadata(BaseModel):
    name: str
    description: str
    parameters: Type[BaseModel]
    require_approval: bool = False

class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, Callable] = {}
        self.metadata: Dict[str, ToolMetadata] = {}

    def register(self, name: str, description: str, parameters: Type[BaseModel], require_approval: bool = False):
        def decorator(func: Callable):
            self.tools[name] = func
            self.metadata[name] = ToolMetadata(
                name=name,
                description=description,
                parameters=parameters,
                require_approval=require_approval
            )
            return func
        return decorator

    def get_tool(self, name: str) -> Optional[Callable]:
        return self.tools.get(name)

    def get_all_metadata(self) -> List[ToolMetadata]:
        return list(self.metadata.values())

    def get_openai_schemas(self) -> List[Dict[str, Any]]:
        schemas = []
        for name, meta in self.metadata.items():
            schemas.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": meta.description,
                    "parameters": meta.parameters.model_json_schema()
                }
            })
        return schemas

registry = ToolRegistry()
