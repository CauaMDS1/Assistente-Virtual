"""Compatibilidade: use jarvis.commands.engine."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from jarvis.commands.engine import MotorComandos

__all__ = ["MotorComandos"]
