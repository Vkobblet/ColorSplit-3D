"""PyInstaller entry point: open the GUI when launched with no arguments."""
import sys

from colorsplit.cli import main


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.argv.append("gui")
    raise SystemExit(main())
