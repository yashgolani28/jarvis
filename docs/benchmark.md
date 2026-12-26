# Workflow orchestration benchmark

Run from the repository root:

```bash
python scripts/benchmark_workflow.py
```

## Recorded development run (2026-12-26)

- Environment: Linux, Python 3.12.16
- Workload: three synthetic no-op tools plus SQLite metadata persistence per run
- Warm-up: 10 runs
- Measured: 100 runs (300 steps)

| Metric | Time |
|---|---:|
| p50 | 1.838 ms |
| p95 | 4.282 ms |
| mean | 2.488 ms |
| maximum | 18.56 ms |

These are a single development-container microbenchmark, not model inference, MCP, Windows desktop, browser automation, real customer workloads, or an SLA. Results vary with filesystem and machine load. Real-model and real-tool evaluation remains a release gate.
