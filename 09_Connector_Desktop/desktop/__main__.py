"""Start the desktop diagnostic interface. No automatic service startup."""
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from .controller import DesktopController

VERSION = "0.0.4"

class App:
    def __init__(self, root):
        self.root = root
        self.controller = DesktopController()
        root.title("Blender Connector")
        root.geometry("650x470")
        root.minsize(550, 430)
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.configure("Title.TLabel", font=("TkDefaultFont", 22, "bold"))
        style.configure("Section.TLabel", font=("TkDefaultFont", 11, "bold"))
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Blender Connector", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Desktop diagnostics  |  v" + VERSION).pack(anchor="w", pady=(0, 16))
        box = ttk.LabelFrame(frame, text="Connection status", padding=12)
        box.pack(fill="x")
        self.service_status = tk.StringVar(value="Stopped")
        self.endpoint = tk.StringVar(value="—")
        for label, variable in [("Local service", self.service_status),
                                ("Endpoint", self.endpoint)]:
            row = ttk.Frame(box)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label).pack(side="left")
            ttk.Label(row, textvariable=variable).pack(side="right")
        for label in ("Blender", "ChatGPT"):
            row = ttk.Frame(box)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label).pack(side="left")
            ttk.Label(row, text="Not integrated").pack(side="right")
        actions = ttk.Frame(frame)
        actions.pack(fill="x", pady=12)
        self.start_button = ttk.Button(actions, text="Start service", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="Stop", command=self.stop)
        self.stop_button.pack(side="left", padx=8)
        self.test_button = ttk.Button(actions, text="Test connection", command=self.test)
        self.test_button.pack(side="left")
        ttk.Label(frame, text="Activity", style="Section.TLabel").pack(anchor="w")
        self.activity = tk.Text(frame, height=7, wrap="word", state="disabled",
                                font=("TkDefaultFont", 10), relief="flat")
        self.activity.pack(fill="both", expand=True, pady=(6, 0))
        self.log("Ready. No service has been started.")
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
        state = self.refresh()
        self.log("Health check: " + state["service"] + ". Blender and ChatGPT are not integrated.")

    def close(self):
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
