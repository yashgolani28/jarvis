import json
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator
from core.tool_registry import registry
from core.config import settings
from services.provider_service import provider_service
from services.voice_engine import voice_engine
import tools.file_tools
import tools.browser_tools
import tools.system_tools
import tools.ui_tools
import tools.memory_tools
from services.memory_service import memory_service
import uuid

class AgentService:
    def __init__(self):
        self.history: List[Dict[str, Any]] = []
        self.system_prompt = (
            "You are Jarvis, a powerful desktop assistant for Windows. "
            "You can help with web searches, file management, and system tasks. "
            "Respond in para point format: use structured paragraphs for explanations "
            "and bullet points for lists or steps. "
            "Always be helpful, concise, and professional. "
            "Use the provided tools if needed."
        )
        self.history.append({"role": "system", "content": self.system_prompt})

    async def run_task(self, prompt: str) -> str:
        """Non-streaming version of run_task for API consistency."""
        full_response = ""
        async for chunk in self.run_task_stream(prompt):
            if chunk["type"] == "content":
                full_response += chunk["delta"]
        return full_response

    async def run_task_stream(self, prompt: str) -> AsyncGenerator[Dict[str, Any], None]:
        voice_engine.stop()
        
        # KEY: RAG Retrieval
        try:
            memories = memory_service.search_chat_history(prompt, n_results=3)
            if memories and memories['documents'] and memories['documents'][0]:
                context_block = "\n\nRelevant past conversations:\n"
                for doc in memories['documents'][0]:
                    context_block += f"---\n{doc}\n"
                
                # We inject this as a system message right before the user prompt
                # But only if it's the first turn in a long time or to provide context.
                # To keep it simple, we inject it once per task run.
                self.history.append({"role": "system", "content": f"Use the following past context if helpful: {context_block}"})
        except Exception as e:
            print(f"RAG Retrieval Error: {e}")

        self.history.append({"role": "user", "content": prompt})
        
        try:
            while True:
                yield {"type": "status", "status": "THINKING"}
                
                tools_schema = registry.get_openai_schemas()
                
                full_content = ""
                sentence_buffer = ""
                tool_calls = []
                
                async for chunk in provider_service.chat_completion_stream(
                    self.history, 
                    tools=tools_schema if tools_schema else None
                ):
                    if 'message' in chunk:
                        delta = chunk['message']
                        
                        # Handle tool calls
                        if 'tool_calls' in delta:
                            for tc in delta['tool_calls']:
                                tool_calls.append(tc)

                        # Handle content
                        if 'content' in delta and delta['content']:
                            content_piece = delta['content']
                            full_content += content_piece
                            yield {"type": "content", "delta": content_piece}
                            
                            sentence_buffer += content_piece
                            
                            # Smart Sentence Splitter: Only split if it's a sentence end (punc + space) 
                            # or a newline, which prevents breaking URLs like google.com
                            if '\n' in content_piece or any(p in content_piece for p in ['. ', '! ', '? ']):
                                text_to_speak = sentence_buffer.strip()
                                if text_to_speak:
                                    # Trigger speech in background
                                    await voice_engine.speak(text_to_speak)
                                    sentence_buffer = ""


                # Final speech buffer
                if sentence_buffer.strip():
                    await voice_engine.speak(sentence_buffer.strip())


                # Record assistant response
                assistant_message = {"role": "assistant", "content": full_content}
                if tool_calls:
                    assistant_message["tool_calls"] = tool_calls
                self.history.append(assistant_message)

                if not tool_calls:
                    # No tools to execute, we are done
                    
                    # KEY: RAG Indexing
                    try:
                        memory_service.index_chat_turn(prompt, full_content, str(uuid.uuid4()))
                    except Exception as e:
                        print(f"RAG Indexing Error: {e}")
                        
                    yield {"type": "status", "status": "IDLE"}
                    return

                # Execute tool calls
                for tool_call in tool_calls:
                    func_name = tool_call['function']['name']
                    func_args = tool_call['function']['arguments']
                    
                    yield {"type": "status", "status": "EXECUTING_TOOL", "tool": func_name}
                    
                    try:
                        tool_func = registry.get_tool(func_name)
                        if not tool_func:
                            result = f"Error: Tool {func_name} not found."
                        else:
                            if isinstance(func_args, str):
                                func_args = json.loads(func_args)
                            
                            meta = registry.metadata.get(func_name)
                            if meta and meta.parameters:
                                args_obj = meta.parameters(**func_args)
                                result = await tool_func(args_obj)
                            else:
                                result = await tool_func(**func_args)
                    except Exception as e:
                        result = {"error": str(e)}

                    self.history.append({
                        "role": "tool",
                        "content": json.dumps(result),
                        "tool_call_id": tool_call.get('id', 'call_' + func_name)
                    })
        finally:
            # After all tools executed, loop back to LLM to process results
            # The status will change to THINKING at the start of the next iteration
            pass


agent_service = AgentService()
