from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    APP_NAME: str = "Jarvis Desktop"
    DEBUG: bool = True
    JARVIS_ACCESS_TOKEN: str = ""
    WORKFLOW_STORE_PATH: str = "workflow_state/workflows.sqlite3"
    MCP_SERVERS_JSON: str = ""
    MODEL_FALLBACKS: str = ""
    
    OPENAI_API_KEY: Optional[str] = None
    MODEL_PROVIDER: str = "local"
    MODEL_NAME: str = "qwen2.5:3b"
    LOCAL_LLM_URL: str = "http://localhost:11434"
    
    APPROVED_FOLDERS: str = "C:/Users/acer/Desktop, C:/Users/acer/Downloads, C:/Users/acer/Documents"
    APPROVED_APPS: str = ""
    GLOBAL_APP_CONTROL: bool = False
    
    @property
    def APPROVED_FOLDERS_LIST(self) -> List[str]:
        return [p.strip() for p in self.APPROVED_FOLDERS.split(",") if p.strip()] if self.APPROVED_FOLDERS else []
        
    @property
    def APPROVED_APPS_LIST(self) -> List[str]:
        return [a.strip() for a in self.APPROVED_APPS.split(",") if a.strip()] if self.APPROVED_APPS else []

    REQUIRE_APPROVAL_FOR_DESTRUCTIVE: bool = True
    DATABASE_URL: str = "sqlite+aiosqlite:///./jarvis.db"
    
    CHROME_PATH: Optional[str] = None
    BROWSER_HEADLESS: bool = True
    BROWSER_USER_DATA_DIR: str = "chrome_data"
    
    STT_PROVIDER: str = "local"
    TTS_PROVIDER: str = "sapi5"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
