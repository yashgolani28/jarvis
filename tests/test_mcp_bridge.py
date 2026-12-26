import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"services/agent"))
from core.mcp_bridge import register_mcp_bridge,parse_servers,call_local_server
from core.tool_registry import ToolRegistry
from core.execution_policy import invoke_registered_tool


class MCPBridgeTests(unittest.IsolatedAsyncioTestCase):
    def test_disabled_and_invalid(self):
        self.assertFalse(register_mcp_bridge(ToolRegistry(),""))
        with self.assertRaises(ValueError):
            parse_servers(json.dumps({"demo":{"script":"relative.py","tools":["add"]}}))

    async def test_allowlist_and_approval(self):
        with tempfile.TemporaryDirectory() as d:
            script=Path(d)/"demo.py"
            script.touch()
            raw=json.dumps({"demo":{"script":str(script),"tools":["add"]}})
            registry=ToolRegistry()
            calls=[]
            async def transport(path,name,args):
                calls.append((path,name,args))
                return {"content":[]}
            self.assertTrue(register_mcp_bridge(registry,raw,transport))
            async def approve(name,args): return True
            args={"server":"demo","tool":"add","arguments":{"left":2}}
            self.assertEqual((await invoke_registered_tool(registry,"mcp_call",args))["error"],"approval_required")
            self.assertEqual((await invoke_registered_tool(registry,"mcp_call",{**args,"tool":"other"},approve))["error"],"mcp_tool_not_allowed")
            self.assertEqual(calls,[])
            result=await invoke_registered_tool(registry,"mcp_call",args,approve)
            self.assertIn("result",result)
            self.assertEqual(calls,[(str(script.resolve()),"add",{"left":2})])

    @unittest.skipUnless(importlib.util.find_spec("mcp"),"optional MCP SDK is not installed")
    async def test_real_stdio_demo_server(self):
        script=Path(__file__).resolve().parents[1]/"examples/mcp_demo_server.py"
        response=await call_local_server(str(script),"add",{"left":2,"right":3})
        self.assertFalse(response.get("isError"))
        self.assertIn("5",json.dumps(response))
