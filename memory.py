"""Compatibilidade: use jarvis.memory.store."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from jarvis.memory.store import GerenciadorMemoria
from jarvis.config.settings import MEMORIA_FILE

__all__ = ["GerenciadorMemoria", "MEMORIA_FILE"]
