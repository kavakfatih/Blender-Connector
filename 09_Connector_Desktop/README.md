# Blender Connector Desktop — core v0.0.3

First diagnostic core, Python standard library only. No UI, Blender add-on, MCP or ChatGPT connection yet.

From the repository root, run:

    python -m unittest discover -s 05_Tests -v

From 09_Connector_Desktop:

    python -m core --self-test

The self-test starts an authenticated loopback service on an OS-assigned port, reads health, stops it. No install, persistent service, internet connection or Blender modification. Health deliberately reports both integrations false. This is an internal transport diagnostic, not proof of MCP integration.

Design: random per-start bearer token, strict Host validation, loopback binding, GET health only, no CORS, no general code execution. HTTP socket timeout is not a complete adversarial security boundary; this prototype must not be exposed to other hosts. Lifecycle methods called from one owner thread. Later UI owns lifecycle; Blender transport and MCP remain separate.
