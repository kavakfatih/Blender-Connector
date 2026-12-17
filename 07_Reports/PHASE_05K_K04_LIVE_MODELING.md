# K04a — GUI-capable synthetic candidate (OPEN)

2026-12-17. K03 Windows headless package accepted at 376d2bc. Separate K04Host and local UI, explicit factory-startup/no-autoexec flags, unsaved dedicated scene, no auto registration/start. K02 remains background-only; K01 names and entrypoints unchanged. Local dialog captures exact preview/session/hash and rejects direct EXEC; cancel revokes session; local frame button only. Lifecycle includes stop, context validation, save/undo/redo pre, scene subscription, and permanent disarm on load until fresh process. No live pairing, adapter, launcher, plugin registration or GUI test yet. Actual headless lifecycle test exercises registration, direct operator refusal, preview tamper, geometry/replay, old bridge refusal, stop/switch and real temporary save/load events. New CI pending; headless test is not genuine GUI approval evidence. K03 artifact retained; same version no longer republished in this workflow. Rollback revert K04a commit. No main merge.

## K04b UI review / local GUI preview harness

Source inspection found result_local accidentally assigned in approval invoke instead of panel draw (undefined result in panel). Corrected before human GUI use and removed unused less-specific trusted approval helper. Added source-only fixed local GUI preview harness: explicit factory launch, local start/plan/approval/apply, no pairing or live tunnel. Its existence is not GUI execution evidence. K04a CI still pending at authoring. K04b CI pending. Revert K04b for rollback.

## K04c isolated stdio/protocol candidate

Add explicit K04 opt-in environment and distinct v4 request path/response marker/pairing; K01/K03 v2 defaults unchanged, no downgrade. K04 adapter defaults disabled, refuses inherited legacy pairing/opt-in, strips API keys, reinit only with enabled client and explicit flag. New six source/frozen tests; actual headless K04 lifecycle + external source/frozen stdio smoke including legacy v2 rejection, unauthorized apply, local trusted preview approval, actual response-loss and replay. No GUI pairing/launcher/package or live plugin registration yet. CI pending. Rollback revert K04c.

## K04a evidence / K04d package candidate

K04a 2db8de8: Windows matrix 50147265411 jobs 154635156886 (4.5.0) and 154635156564 (5.3.1) both SUCCESS; 140 source tests, 6 K01/5 K03 frozen repeats, K03 extracted verification and actual K04A_REAL_BLENDER_LIFECYCLE_OK both versions. K04a panel draw defect corrected in K04b; this headless evidence is not actual GUI rendering. K04d adds separately versioned K04 candidate ZIP, exact allowlist and hashes, 6 dummy package tests, local GUI/preview and explicit candidate tunnel launcher, syntax checks and actual extracted frozen/headless CI. Live tunnel and GUI launcher NOT executed by CI; only explicit human authorization can run them. Prior R2/K03 artifacts untouched. No plugin registration or secret changes, no main merge. K04c/d CI pending. Revert K04d for rollback.
