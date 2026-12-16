"""PyInstaller entry point; no silent install or autostart."""
import sys
if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        from desktop.controller import DesktopController
        controller = DesktopController()
        try:
            controller.start()
            assert controller.status()["service"] == "running"
        finally:
            controller.stop()
    elif not sys.argv[1:]:
        from desktop.__main__ import main
        main()
    else:
        raise SystemExit(2)
