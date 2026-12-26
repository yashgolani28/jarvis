"""Bounded, same-provider fallback. Never replay a partially streamed response."""
from contextlib import aclosing
import time


def model_candidates(primary, fallback_csv=""):
    names = [primary] + [name.strip() for name in fallback_csv.split(",") if name.strip()]
    if any(not isinstance(name,str) or not name or len(name)>200 for name in names):
        raise ValueError("Invalid model name")
    return list(dict.fromkeys(names))[:4]


async def stream_with_fallback(models, open_stream, report=lambda event:None):
    last_error = None
    for name in models:
        started = time.perf_counter()
        emitted = False
        try:
            stream = await open_stream(name)
            async with aclosing(stream):
                async for raw in stream:
                    chunk = raw if isinstance(raw,dict) else raw.model_dump(mode="json",exclude_none=True)
                    if not emitted:
                        report({"event":"model_selected","model":name,
                                "first_chunk_ms":round((time.perf_counter()-started)*1000)})
                    emitted = True
                    yield {**chunk, "model":name}
            if not emitted:
                raise RuntimeError("Empty model stream")
            report({"event":"model_finished","model":name,"elapsed_ms":round((time.perf_counter()-started)*1000)})
            return
        except Exception as exc:
            report({"event":"model_failed","model":name,"partial":emitted})
            if emitted:
                raise
            last_error = exc
    raise RuntimeError("All configured models failed before output") from last_error
