import ollama
from typing import List, Dict, Any, Optional
import asyncio
from core.config import settings

class ProviderService:
    def __init__(self):
        self.client = ollama.AsyncClient(host=settings.LOCAL_LLM_URL)
        self.model = settings.MODEL_NAME

    async def ensure_model_pulled(self):
        try:
            models = await self.client.list()
            # Handle different versions of ollama-python
            model_list = models.get('models', []) if isinstance(models, dict) else models.models
            downloaded = any(
                (m.get('name', '') if isinstance(m, dict) else getattr(m, 'model', getattr(m, 'name', ''))).startswith(self.model)
                for m in model_list
            )
            
            if not downloaded:
                await self.client.pull(self.model)
        except Exception as e:
            print(f"Error checking/pulling model {self.model}: {str(e)}")

    async def chat_completion_stream(
        self, 
        messages: List[Dict[str, str]], 
        tools: Optional[List[Dict[str, Any]]] = None
    ):
        options = {
            "keep_alive": -1
        }
        
        async for chunk in await self.client.chat(
            model=self.model,
            messages=messages,
            tools=tools,
            stream=True,
            options=options
        ):
            yield chunk

provider_service = ProviderService()
