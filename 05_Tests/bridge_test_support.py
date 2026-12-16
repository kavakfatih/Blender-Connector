"""Thread pump for tests OUTSIDE Blender only."""
import threading

def pumped(base):
    class PumpedBridge(base):
        def start(self):
            super().start()
            self._halt = threading.Event()
            def pump():
                while not self._halt.is_set():
                    self.poll()
                    self._halt.wait(0.005)
            self._worker = threading.Thread(target=pump, daemon=True)
            self._worker.start()
        def stop(self):
            if hasattr(self, "_halt") and threading.current_thread() is not self._worker:
                self._halt.set()
                self._worker.join()
            super().stop()
    return PumpedBridge
