"""Local diagnostic UI and read-only Blender pairing."""
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from .controller import DesktopController
from .blender_client import BlenderSession, BridgeError, PairingError

VERSION = "0.0.7"

class App:
    def __init__(self, root):
        self.root = root
        self.controller = DesktopController()
        self.blender = BlenderSession()
        root.title("Blender Connector")
        root.geometry("850x660")
        root.minsize(680, 590)
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.configure("Title.TLabel", font=("TkDefaultFont", 22, "bold"))
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Blender Connector", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Read-only diagnostics  |  v" + VERSION).pack(anchor="w", pady=(0, 14))
        box = ttk.LabelFrame(frame, text="Connection status", padding=12)
        box.pack(fill="x")
        self.service_status = tk.StringVar(value="Stopped")
        self.endpoint = tk.StringVar(value="—")
        self.blender_status = tk.StringVar(value="Not paired")
        for label, variable in [("Local diagnostic service", self.service_status),
                                ("Service endpoint", self.endpoint),
                                ("Blender", self.blender_status)]:
            row = ttk.Frame(box)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label).pack(side="left")
            ttk.Label(row, textvariable=variable).pack(side="right")
        row = ttk.Frame(box)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="ChatGPT").pack(side="left")
        ttk.Label(row, text="Not integrated").pack(side="right")
        actions = ttk.Frame(frame)
        actions.pack(fill="x", pady=(10, 5))
        self.start_button = ttk.Button(actions, text="Start service", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="Stop service", command=self.stop)
        self.stop_button.pack(side="left", padx=6)
        self.test_button = ttk.Button(actions, text="Test service", command=self.test)
        self.test_button.pack(side="left")
        pairing = ttk.Frame(frame)
        pairing.pack(fill="x", pady=5)
        ttk.Button(pairing, text="Pair from clipboard", command=self.pair).pack(side="left")
        ttk.Button(pairing, text="Disconnect Blender", command=self.disconnect).pack(side="left", padx=6)
        self.read_button = ttk.Button(pairing, text="Read scene", command=self.read_scene)
        self.read_button.pack(side="left")
        self.scene_info = tk.StringVar(value="No scene loaded")
        ttk.Label(frame, textvariable=self.scene_info, wraplength=720).pack(anchor="w", pady=(8, 4))
        table_frame = ttk.Frame(frame)
        table_frame.pack(fill="both", expand=True)
        columns = ("name", "type", "dimensions")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=7)
        for key, title, width in [("name", "Object", 260), ("type", "Type", 100),
                                   ("dimensions", "Dimensions (Blender units)", 280)]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width)
        scrollbar = ttk.Scrollbar(table_frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        ttk.Label(frame, text="Activity").pack(anchor="w", pady=(8, 2))
        self.activity = tk.Text(frame, height=5, wrap="word", state="disabled", relief="flat")
        self.activity.pack(fill="x")
        self.log("Ready. Pairing and service start require explicit action.")
        self.refresh()

    def log(self, message):
        self.activity.configure(state="normal")
        self.activity.insert("end", datetime.now().strftime("%H:%M:%S") + "  " + message + "\n")
        if int(self.activity.index("end-1c").split(".")[0]) > 200:
            self.activity.delete("1.0", "2.0")
        self.activity.see("end")
        self.activity.configure(state="disabled")

    def refresh(self):
        state = self.controller.status()
        self.service_status.set(state["service"].capitalize())
        self.endpoint.set(state["endpoint"] or "—")
        running = self.controller.running
        self.start_button.configure(state="disabled" if running else "normal")
        self.stop_button.configure(state="normal" if running else "disabled")
        self.test_button.configure(state="normal" if running else "disabled")
        self.blender_status.set(self.blender.status())
        self.read_button.configure(state="normal" if self.blender.paired else "disabled")
        return state

    def start(self):
        try:
            self.controller.start()
            self.log("Local service started.")
        except (OSError, RuntimeError):
            self.log("Service startup failed.")
        self.test()

    def stop(self):
        try:
            self.controller.stop()
            self.log("Local service stopped.")
        except (OSError, RuntimeError):
            self.log("Service shutdown failed.")
        self.refresh()

    def test(self):
        self.log("Health check: " + self.refresh()["service"] + ".")

    def clear_scene(self):
        for item in self.table.get_children():
            self.table.delete(item)
        self.scene_info.set("No scene loaded")

    def pair(self):
        try:
            raw = self.root.clipboard_get()
            self.blender.pair(raw)
        except (tk.TclError, PairingError, BridgeError):
            self.log("Pairing failed. Copy current local pairing details from Blender.")
        else:
            self.clear_scene()
            # Clear current clipboard when possible; OS history may still retain it.
            try:
                self.root.clipboard_clear()
            except tk.TclError:
                pass
            self.log("Local pairing accepted.")
        self.refresh()

    def disconnect(self):
        self.blender.disconnect()
        self.clear_scene()
        self.log("Blender disconnected.")
        self.refresh()

    def read_scene(self):
        self.clear_scene()
        try:
            scene = self.blender.read_scene()
        except BridgeError:
            self.log("Scene unavailable. Check Blender bridge and retry.")
        else:
            units = scene["units"]
            self.scene_info.set(f'{scene["scene"]}  |  {scene["object_count"]} objects  |  '
                                f'{units["system"]}, scale {units["scale_length"]:g}'
                                + ("  |  First 200 shown" if scene["objects_truncated"] else ""))
            for obj in scene["objects"]:
                dims = " × ".join(format(v, ".6g") for v in obj["dimensions_bu"])
                self.table.insert("", "end", values=(obj["name"], obj["type"], dims))
            self.log("Read-only scene snapshot received.")
        self.refresh()

    def close(self):
        self.blender.disconnect()
        try:
            self.controller.stop()
        except (OSError, RuntimeError):
            self.log("Service shutdown failed; close cancelled.")
            return
        self.root.destroy()

def main():
    root = tk.Tk()
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
