# FAZ 05K.01 — K00 write-class feasibility

Candidate v0.0.11-k00; previous v0.0.10 adapter and v0.0.7 Blender add-on untouched. Standalone stdio process, read-only default, exact local opt-in, no Blender imports/bridge/client, no project file or network tools. Only temporary UUIDv4-keyed counter (128 unique increments max); session binding prevents accidental replay after restart; same child refresh preserves state. Both tools advertise truthful annotations. No arbitrary code, reset or filesystem tools.

| Evidence | Status |
|---|---|
| Source subprocess suite + 05J regression | PASS — 78/78 Windows source tests |
| Frozen Windows EXE K00 subprocess suite | PASS — 9/9 frozen Windows EXE tests |
| PowerShell syntax and artifact digest | PASS — parser, package and artifact upload |
| Normal Chat discovery including write classification | NOT RUN |
| User authorization + real 0→1, read-back, replay stays 1 | NOT RUN |
| Shutdown and local cleanup | NOT RUN |

Commands: python -m unittest discover -s 05_Tests -v; set BC_TEST_WRITE_PROBE_EXE to built EXE and repeat test_write_probe.py. CI performs both, then launcher parser and packaging. Local instructions: [Windows K00](../06_Installers/Windows/K00_WRITE_PROBE.md).

Design decisions: a separate EXE rather than augmenting accepted 05J; session_id required in each write to avoid stale retry across child restarts; 128-record cap, no eviction, no remotely callable reset. Launcher authorization is process-scoped, not per-operation Blender authorization. Real Chat approval UI and plan permissions are unverified. No live local access, install, scene changes, main merge, or macOS work. If plan or client refuses write-class discovery/call, record BLOCKED and stop. K01–K06 gated behind K00; this probe is not product write authorization.

Rollback: stop K00 foreground tunnel, verify process/health/variables, then restore previous v0.0.10 read-only launcher only with local consent. No change to that package or add-on.

## Windows CI evidence — 2026-12-17

- Pinned source commit: `87da24449cc7d5c5c444c5fceefa62383b101cc4`.
- [Windows K00 run 50116431680](https://github.com/kavakfatih/Blender-Connector/actions/runs/50116431680), job 154526769298: completed success; logs confirm 78 source tests and 9 repeated frozen EXE tests, both OK; PowerShell parser and packaging success.
- [Artifact 17144633863](https://github.com/kavakfatih/Blender-Connector/actions/runs/50116431680/artifacts/17144633863), outer artifact SHA-256: `d21db66330cb5cd459424f9ed318476ab1021d821ba1295105930fdc496d0f65`. Verify the downloaded outer archive against this independently recorded GitHub Actions digest before extraction, then the inner ZIP against the included .sha256 file. Inner digest not separately obtained by agent; local verification and launcher inspection pending.
- General regression run 50116431594: Windows and Ubuntu jobs PASS when checked; macOS pending, no macOS product work. Live K00 remains NOT RUN. No local execution or write authorization inferred from CI. No main merge.
