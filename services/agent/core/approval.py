"""One connection, one approval request, one decision."""
import asyncio
import json
import secrets

class ApprovalBroker:
    def __init__(self, send, timeout=60):
        self.send, self.timeout = send, timeout
        self.pending = None
        self.closed = False

    async def request(self, name, arguments):
        if self.closed or self.pending is not None:
            return False
        try:
            raw = json.dumps(arguments, allow_nan=False, ensure_ascii=True)
            if len(raw.encode("utf-8")) > 65536:
                return False
            snapshot = json.loads(raw)
        except (ValueError, TypeError):
            return False
        request_id = secrets.token_urlsafe(24)
        future = asyncio.get_running_loop().create_future()
        self.pending = (request_id, future)
        try:
            await self.send({"type":"approval_requested", "request_id":request_id,
                             "tool_name":name, "arguments":snapshot})
            return await asyncio.wait_for(future, self.timeout) is True
        except (asyncio.TimeoutError, OSError, RuntimeError):
            return False
        finally:
            self.pending = None
            if not future.done():
                future.cancel()
            if not self.closed:
                try:
                    await self.send({"type":"approval_closed", "request_id":request_id})
                except Exception:
                    pass

    def resolve(self, request_id, approved):
        if self.closed or self.pending is None or type(approved) is not bool:
            return False
        expected, future = self.pending
        if request_id != expected or future.done():
            return False
        future.set_result(approved)
        return True

    def close(self):
        self.closed = True
        if self.pending and not self.pending[1].done():
            self.pending[1].set_result(False)
