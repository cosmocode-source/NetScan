"""
main.py
-------
NetScan entry point.

Run this file to launch the GUI:
    python main.py

The script path is added to sys.path so all imports resolve correctly
regardless of which directory you run the command from.
"""

import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.app import App


def main() -> None:
    app = App()
    app.run()


if __name__ == "__main__":
    main()
