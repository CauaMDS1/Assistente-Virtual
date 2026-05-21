"""
╔══════════════════════════════════════════════════════════════╗
║           JARVIS — Assistente de Voz IA                      ║
║                                                              ║
║  Instalar dependências:                                      ║
║    pip install speechrecognition pyaudio pyttsx3             ║
║    pip install customtkinter groq edge-tts pygame            ║
║    pip install pillow                                        ║
║    pip install selenium webdriver-manager                    ║
║                                                              ║
║  No Windows, se pyaudio falhar:                              ║
║    pip install pipwin && pipwin install pyaudio              ║
║                                                              ║
║  API Groq  GRATUITA em: https://console.groq.com             ║
╚══════════════════════════════════════════════════════════════╝
"""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from jarvis.main import main


if __name__ == "__main__":
    main()
