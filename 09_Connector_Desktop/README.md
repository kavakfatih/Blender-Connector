# Blender Connector Desktop — v0.0.4 development candidate

The Python standard-library diagnostic core now has a first desktop interface using Tkinter. No Blender add-on, MCP bridge or real ChatGPT integration yet. No installer.

From repository root:

    python -m unittest discover -s 05_Tests -v

From 09_Connector_Desktop:

    python -m core --self-test
    python -m desktop

Tkinter and a graphical session are required for the UI; the controller tests do not require a display. UI launch has not been verified on a real desktop. Start/stop/test operate on the real authenticated loopback health service; service starts only on explicit click. Activity log is in memory and does not contain tokens. Blender and ChatGPT remain explicitly not integrated.

Core version 0.0.3; desktop version 0.0.4. Tkinter selected for the diagnostic prototype to avoid Qt dependencies; PySide6 remains an option subject to distribution/license review. Core uses loopback, OS-assigned port, per-start bearer token and strict Host validation. Not an MCP server; no internet exposure.
