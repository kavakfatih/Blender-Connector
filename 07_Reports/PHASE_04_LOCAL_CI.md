# v0.0.6 local integration evidence
2026-12-16; commit 48fc13af7f6a594ac5e8b7e7e25dd30373568019.
https://github.com/kavakfatih/Blender-Connector/actions/runs/49824398163
Windows 153515285656: 42/42 OK (5.095s); Ubuntu 153515285571: 42/42 OK (2.809s). CLI self-test success. macOS queued. Synthetic scene, no actual bpy or GUI.
Safety review: Blender docs explicitly warn against background Python threads, even without bpy calls: https://docs.blender.org/api/4.5/info_gotcha.html . v0.0.7 changes Blender-side bridge to bounded nonblocking poll on main thread; test harness uses threads only outside Blender. Real Blender smoke and new tests pending. Desktop diagnostic service remains threaded outside Blender.
