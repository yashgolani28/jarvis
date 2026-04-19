from pydantic import BaseModel, Field
from core.tool_registry import registry
from core.permission_manager import permission_manager
import os

class FilePath(BaseModel):
    path: str = Field(..., description="The absolute or relative path to the file/folder.")

class WriteFileArgs(BaseModel):
    path: str = Field(..., description="The path to write to.")
    content: str = Field(..., description="The content to write.")

@registry.register(
    name="list_files",
    description="List files and folders in a given directory.",
    parameters=FilePath
)
async def list_files(args: FilePath):
    success, error = permission_manager.is_path_safe(args.path)
    if not success:
        return {"error": error}
    
    try:
        items = os.listdir(args.path)
        return {"items": items}
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="read_file",
    description="Read the contents of a file.",
    parameters=FilePath
)
async def read_file(args: FilePath):
    success, error = permission_manager.is_path_safe(args.path)
    if not success:
        return {"error": error}
    
    try:
        with open(args.path, "r", encoding="utf-8") as f:
            return {"content": f.read()}
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="write_file",
    description="Write content to a file. Requires user approval.",
    parameters=WriteFileArgs,
    require_approval=True
)
async def write_file(args: WriteFileArgs):
    success, error = permission_manager.is_path_safe(args.path)
    if not success:
        return {"error": error}
    
    try:
        os.makedirs(os.path.dirname(args.path), exist_ok=True)
        with open(args.path, "w", encoding="utf-8") as f:
            f.write(args.content)
        return {"status": "success", "path": args.path}
    except Exception as e:
        return {"error": str(e)}
