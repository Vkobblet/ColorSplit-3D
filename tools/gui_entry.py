"""PyInstaller entry point: open the GUI when launched with no arguments."""
import sys

from colorsplit.cli import main

def verify_gui_launch():
    """Exercise the packaged Qt plugin and actual main window for release CI."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from colorsplit.gui import Window

    app = QApplication([sys.argv[0]])
    window = Window()
    window.show()

    def check():
        ready = window.isVisible() and window.open_button.isEnabled() and not window.export_button.isEnabled()
        print(f"Packaged Qt window visible={window.isVisible()} ready={ready}", flush=True)
        app.exit(0 if ready else 1)

    QTimer.singleShot(0, check)
    return app.exec()


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify-gui-launch"]:
        raise SystemExit(verify_gui_launch())
    if len(sys.argv) == 1:
        sys.argv.append("gui")
    raise SystemExit(main())
