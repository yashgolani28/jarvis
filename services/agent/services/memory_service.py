import chromadb
from chromadb.utils import embedding_functions
import os
from typing import List, Dict, Any

class MemoryService:
    def __init__(self):
        self.persist_directory = os.path.join("services", "agent", "memory_db")
        self.client = chromadb.PersistentClient(path=self.persist_directory)
        
        # Using a simple local embedding function
        self.emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        
        self.collection = self.client.get_or_create_collection(
            name="jarvis_memory",
            embedding_function=self.emb_fn
        )
        
        # NEW: Dedicated collection for chat history
        self.chat_collection = self.client.get_or_create_collection(
            name="chat_history",
            embedding_function=self.emb_fn
        )

    def add_document(self, text: str, metadata: Dict[str, Any], doc_id: str):
        self.collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[doc_id]
        )

    def index_chat_turn(self, user_content: str, assistant_content: str, doc_id: str):
        text = f"User: {user_content}\nAssistant: {assistant_content}"
        self.chat_collection.add(
            documents=[text],
            metadatas=[{"role": "chat_memory", "timestamp": str(os.times())}], # Simple timestamp
            ids=[doc_id]
        )

    def search_chat_history(self, query: str, n_results: int = 3):
        results = self.chat_collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results

    def search(self, query: str, n_results: int = 3):
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results

memory_service = MemoryService()
