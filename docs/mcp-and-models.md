# Optional integrations

## MCP tools

Install the optional dependency in the agent's environment:

```bash
pip install -r requirements-mcp.txt
```

The bridge is disabled until you set `MCP_SERVERS_JSON` in your local backend environment. Example (replace the path with the absolute location of the included demo):

```env
MCP_SERVERS_JSON={"demo":{"script":"C:/Jarvis/examples/mcp_demo_server.py","tools":["add"]}}
```

Only explicitly configured trusted local Python scripts and named tools are available. The model cannot set the executable or script path. All MCP calls require interactive approval; call arguments are visible before execution. Each call opens and closes a stdio session with a 30-second timeout. Never configure an untrusted script: it runs with your operating-system permissions and is not sandboxed by MCP. No automatic server installation or remote endpoint discovery occurs.

Use the workflow editor with:

```json
{"name":"Local MCP demo","steps":[{"tool":"mcp_call","arguments":{"server":"demo","tool":"add","arguments":{"left":2,"right":3}}}]}
```

See the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) for stdio client/server documentation.

## Ollama model fallback

```env
MODEL_NAME=qwen2.5:3b
MODEL_FALLBACKS=llama3.2:3b
LOCAL_LLM_URL=http://localhost:11434
```

Install configured fallback models yourself. The agent tries up to four distinct candidates on the same configured Ollama host when a model fails before streaming any output. It never replays a partially streamed reply and never switches to a cloud provider automatically. Local logs report selected model, first-chunk time, completion time and failure state without logging prompt content.

This is availability fallback, not semantic quality routing or a real-model benchmark. Review the configured host before processing sensitive data.

## Persistent workflow state

The workflow database retains only run metadata (name, state, counts, tool names and timings), not raw results or tool inputs. Saved templates intentionally retain the exact arguments you save. Use a trusted local directory and avoid including credentials in names or templates. Deleting a template does not securely erase underlying SQLite pages or backups.
