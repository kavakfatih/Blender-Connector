# Blender Connector Desktop v0.0.6 (development candidate)
Standard library desktop diagnostics and read-only Blender pairing. No ChatGPT bridge, mutation, image capture or installer yet.

From repository root: python -m unittest discover -s 05_Tests -v
From 09_Connector_Desktop: python -m core --self-test ; python -m desktop

Tkinter and GUI session required. Pair from clipboard reads only a strict loopback endpoint and ephemeral token copied by the Blender Add-on v0.0.5. No arbitrary host, proxy, redirect, shell or file access. Pairing token kept in memory and not logged; clipboard cleared after success where possible, OS clipboard history may retain credentials. Do not paste pairing details into ChatGPT. Blender scene reads independent of local diagnostic service. Start Blender bridge explicitly; changing .blend stops bridge. Scene table shows object name/type and raw dimensions in Blender units, scale shown separately. No claim of CAD measurement tolerance. First 200 objects only. Status checked on explicit actions, not continuously; network operations can briefly block UI. Actual Blender, Tkinter and OS behavior unverified.

Rollback: close desktop, stop/unregister add-on, discard development branch or revert changes. No autostart or system changes.
