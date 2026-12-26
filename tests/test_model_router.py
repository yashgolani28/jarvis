import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"services/agent"))
from core.model_router import model_candidates,stream_with_fallback


class ModelRouterTests(unittest.IsolatedAsyncioTestCase):
    def test_candidate_dedup_and_limit(self):
        self.assertEqual(model_candidates("a","a,b,c,d,e"),["a","b","c","d"])

    async def test_pre_output_fallback(self):
        attempts=[]
        async def open_stream(name):
            attempts.append(name)
            if name=="a": raise OSError("offline")
            async def stream():
                yield {"message":{"content":"ok"}}
            return stream()
        chunks=[c async for c in stream_with_fallback(["a","b"],open_stream)]
        self.assertEqual(attempts,["a","b"])
        self.assertEqual(chunks[0]["model"],"b")

    async def test_no_replay_after_partial_output(self):
        attempts=[]
        async def open_stream(name):
            attempts.append(name)
            async def stream():
                yield {"message":{"content":"partial"}}
                raise OSError("interrupted")
            return stream()
        with self.assertRaises(OSError):
            async for _ in stream_with_fallback(["a","b"],open_stream): pass
        self.assertEqual(attempts,["a"])
