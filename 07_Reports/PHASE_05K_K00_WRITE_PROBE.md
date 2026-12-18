# FAZ 05K.01 — K00 write-class feasibility

Candidate v0.0.11-k00; previous v0.0.10 adapter and v0.0.7 Blender add-on untouched. Standalone stdio process, read-only default, exact local opt-in, no Blender imports/bridge/client, no project file or network tools. Only temporary UUIDv4-keyed counter (128 unique increments max); session binding prevents accidental replay after restart; same child refresh preserves state. Both tools advertise truthful annotations. No arbitrary code, reset or filesystem tools.

| Evidence | Status |
|---|---|
| Source subprocess suite + 05J regression | PASS — 78/78 Windows source tests |
| Frozen Windows EXE K00 subprocess suite | PASS — 9/9 frozen Windows EXE tests |
| PowerShell syntax and artifact digest | PASS — parser, package and artifact upload |
| Normal Chat discovery including write classification | PASS — both tools exposed; candidate annotation independently verified in CI |
| User authorization + real 0→1, read-back, replay stays 1 | PASS — actual normal Chat MCP calls; separate platform approval UI not observed |
| Shutdown and local cleanup | PARTIAL PASS — /readyz unreachable; four environment checks False; child exit and clipboard history unconfirmed |

Commands: python -m unittest discover -s 05_Tests -v; set BC_TEST_WRITE_PROBE_EXE to built EXE and repeat test_write_probe.py. CI performs both, then launcher parser and packaging. Local instructions: [Windows K00](../06_Installers/Windows/K00_WRITE_PROBE.md).

Design decisions: a separate EXE rather than augmenting accepted 05J; session_id required in each write to avoid stale retry across child restarts; 128-record cap, no eviction, no remotely callable reset. Launcher authorization is process-scoped, not per-operation Blender authorization. Real Chat approval UI and plan permissions are unverified. No live local access, install, scene changes, main merge, or macOS work. If plan or client refuses write-class discovery/call, record BLOCKED and stop. K01–K06 gated behind K00; this probe is not product write authorization.

Rollback: stop K00 foreground tunnel, verify process/health/variables, then restore previous v0.0.10 read-only launcher only with local consent. No change to that package or add-on.

## Windows CI evidence — 2026-12-17

- Pinned source commit: `87da24449cc7d5c5c444c5fceefa62383b101cc4`.
- [Windows K00 run 50116431680](https://github.com/kavakfatih/Blender-Connector/actions/runs/50116431680), job 154526769298: completed success; logs confirm 78 source tests and 9 repeated frozen EXE tests, both OK; PowerShell parser and packaging success.
- [Artifact 17144633863](https://github.com/kavakfatih/Blender-Connector/actions/runs/50116431680/artifacts/17144633863), outer artifact SHA-256: `d21db66330cb5cd459424f9ed318476ab1021d821ba1295105930fdc496d0f65`. Verify the downloaded outer archive against this independently recorded GitHub Actions digest before extraction, then the inner ZIP against the included .sha256 file. Inner digest not separately obtained by agent; local verification and launcher inspection pending.
- General regression run 50116431594: Windows and Ubuntu jobs PASS when checked; macOS pending, no macOS product work. Live K00 remains NOT RUN. No local execution or write authorization inferred from CI. No main merge.

## BC-TEST-011 — live K00 evidence, 2026-12-17

Windows PowerShell 5.1, Tunnel Client v0.0.23 (previously established), private personal Plus normal Chat, probe v0.0.11-k00. User provided matching outer artifact digest and inner ZIP SHA-256 `8bd14b5c7bf0dda7367becc85012c4bfc8ef5b595261080df6df4a4a5d5b47a6`, extracted three files and displayed matching launcher source. Local readiness returned ready; control-plane polling with zero consecutive failures; stdio child running before discovery. After app tool refresh, both new tools were available in normal Chat. Initial actual read returned Windows, v0.0.11-k00, write_enabled=true, counter=0. User explicitly authorized the write and identical-ID replay sequence in chat. Actual MCP calls returned:

| Call | Counter | before | after | replayed |
|---|---:|---:|---:|---|
| read | 0 | — | — | — |
| increment | 1 | 0 | 1 | false |
| read | 1 | — | — | — |
| increment, same UUID | 1 | 0 | 1 | true |
| read | 1 | — | — | — |

All responses had status=ok and the same process session UUID; both writes returned the same request UUID. This is real process-memory mutation, not Blender mutation. Local opt-in evidenced by write_enabled=true; separate ChatGPT approval dialog not independently observed. No secrets, pairing, or scene data recorded. UUID values omitted from repository as unnecessary. Final shutdown, child exit, environment/clipboard cleanup and separate approval-dialog observation remain unverified. K00 write feasibility PASS; full BC-TEST-011 closeout PENDING. K01–K06 not started; no main merge.

## Closeout evidence

User provided PowerShell output from K00WriteProbe: CONTROL_PLANE_API_KEY, BLENDER_CONNECTOR_PAIRING, BLENDER_CONNECTOR_TUNNEL_REINIT and BLENDER_CONNECTOR_K00_WRITE all False; /readyz at 127.0.0.1:8080 failed with WebCmdletWebResponseException (connection unavailable). This proves local health endpoint unavailable at check time and absence of those variables in the checked shell, not independent child-exit proof or clipboard-history cleanup. Separate platform approval UI not reported. K00 feasibility gate PASS per design; closeout partial. Offline K01 development may proceed without any local install, new write session or Blender access. Before next local pilot verify child exit and clipboard cleanup. Main unchanged.
