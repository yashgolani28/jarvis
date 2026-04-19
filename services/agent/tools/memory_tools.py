from core.tool_registry import registry
from services.memory_service import memory_service
from pydantic import BaseModel, Field

class SearchMemoryArgs(BaseModel):
    query: str = Field(..., description="The query to search for in personal history or documents.")

@registry.register(
    name="search_personal_memory",
    description="Search through your personal documents, notes, and past interactions.",
    parameters=SearchMemoryArgs
)
async def search_personal_memory(args: SearchMemoryArgs):
    """
    Search through your personal documents, notes, and past interactions.
    """
    try:
        results = memory_service.search(args.query)
        return {"results": results['documents']}
    except Exception as e:
        return {"error": str(e)}

class StoreMemoryArgs(BaseModel):
    content: str = Field(..., description="The information to remember.")
    tag: str = Field(..., description="A short category or tag for this memory.")

@registry.register(
    name="store_personal_memory",
    description="Store important information to remember for later.",
    parameters=StoreMemoryArgs,
    require_approval=True
)
async def store_personal_memory(args: StoreMemoryArgs):
    """
    Store important information to remember for later.
    """
    import uuid
    doc_id = str(uuid.uuid4())
    memory_service.add_document(args.content, {"tag": args.tag}, doc_id)
    return {"status": "Information remembered."}
