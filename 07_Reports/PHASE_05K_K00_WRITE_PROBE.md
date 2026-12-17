# FAZ 05K.01 — K00 write-class feasibility

Candidate v0.0.11-k00; previous v0.0.10 adapter and v0.0.7 Blender add-on untouched. Standalone stdio process, read-only default, exact local opt-in, no Blender imports/bridge/client, no project file or network tools. Only temporary UUIDv4-keyed counter (128 unique increments max); session binding prevents accidental replay after restart; same child refresh preserves state. Both tools advertise truthful annotations. No arbitrary code, reset or filesystem tools.

| Evidence | Status |
|---|---|
| Source subprocess suite + 05J regression | NOT RUN at implementation |
| Frozen Windows EXE K00 subprocess suite | NOT RUN at implementation |
| PowerShell syntax and artifact digest | NOT RUN at implementation |
| Normal Chat discovery including write classification | NOT RUN |
| User authorization + real 0→1, read-back, replay stays 1 | NOT RUN |
| Shutdown and local cleanup | NOT RUN |

Commands: python -m unittest discover -s 05_Tests -v; set BC_TEST_WRITE_PROBE_EXE to built EXE and repeat test_write_probe.py. CI performs both, then launcher parser and packaging. Local instructions: [Windows K00](../06_Installers/Windows/K00_WRITE_PROBE.md).

Design decisions: a separate EXE rather than augmenting accepted 05J; session_id required in each write to avoid stale retry across child restarts; 128-record cap, no eviction, no remotely callable reset. Launcher authorization is process-scoped, not per-operation Blender authorization. Real Chat approval UI and plan permissions are unverified. No live local access, install, scene changes, main merge, or macOS work. If plan or client refuses write-class discovery/call, record BLOCKED and stop. K01–K06 gated behind K00; this probe is not product write authorization.

Rollback: stop K00 foreground tunnel, verify process/health/variables, then restore previous v0.0.10 read-only launcher only with local consent. No change to that package or add-on.
