from pydantic import BaseModel, Field
from core.tool_registry import registry
from services.ui_service import ui_service
from typing import Optional

class UIWindowListArgs(BaseModel):
    pass

class UIClickArgs(BaseModel):
    window_title: str = Field(..., description="The title of the window to interact with.")
    control_name: str = Field(..., description="The name of the button or element to click.")

class UITypeArgs(BaseModel):
    window_title: str = Field(..., description="The title of the window to interact with.")
    text: str = Field(..., description="The text to type.")
    control_name: Optional[str] = Field(None, description="The name of the input field to type into.")

@registry.register(
    name="ui_list_windows",
    description="List all visible desktop application windows.",
    parameters=UIWindowListArgs
)
async def ui_list_windows(args: UIWindowListArgs):
    return {"windows": ui_service.list_windows()}

@registry.register(
    name="ui_click",
    description="Click an element in a specific desktop application window. Requires approval.",
    parameters=UIClickArgs,
    require_approval=True
)
async def ui_click(args: UIClickArgs):
    success = ui_service.click_element(args.window_title, args.control_name)
    return {"status": "success" if success else "failed"}

@registry.register(
    name="ui_type",
    description="Type text into a specific desktop application window. Requires approval.",
    parameters=UITypeArgs,
    require_approval=True
)
async def ui_type(args: UITypeArgs):
    success = ui_service.type_text(args.window_title, args.text, args.control_name)
    return {"status": "success" if success else "failed"}
