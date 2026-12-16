# Desktop extension — architecture decision (2026-12-16)

Owner approved proceeding with a real local desktop connector, with manual intervention only at critical checks. Phase 00 remains blocked and is not waived. The initial roadmap remains the main baseline; the desktop workstream may proceed in parallel.

Desktop workstream: 01 core/health, 02 UI, 03 Blender add-on, 04 local integration, 05 ChatGPT integration, 06 viewport, 07 modeling/animation, 08 security, 09 packaging, 10 validation. These are the revised workstream numbers, not completion of the original gates. Keep ONAY 01–03 from original roadmap; require evidence before acceptance.

Python stdlib core first; PySide6 UI/PyInstaller tentative, dependency/license review before adding. Windows first for packaging; macOS remains target. No auto-install, startup registration, firewall changes, tunnel or original scene modification without explicit user action. Use separate development branch and draft PR. Remind owner only when local install, permission, real application validation or critical decision is needed; otherwise proceed on 'devam et'. No background assistant work assumed.
