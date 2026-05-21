"""Compatibilidade: use jarvis.ui.app."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from jarvis.ui.app import App

__all__ = ["App"]
