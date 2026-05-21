"""Compatibilidade: use jarvis.browser.controller."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from jarvis.browser.controller import ControladorNavegador

__all__ = ["ControladorNavegador"]
