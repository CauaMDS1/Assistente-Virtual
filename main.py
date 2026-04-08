"""
╔══════════════════════════════════════════════════════════════╗
║           JARVIS — Assistente de Voz IA                      ║
║                                                              ║
║  Instalar dependências:                                      ║
║    pip install speechrecognition pyaudio pyttsx3             ║
║    pip install customtkinter groq edge-tts pygame            ║
║    pip install google-generativeai pillow                    ║
║    pip install selenium webdriver-manager                    ║
║                                                              ║
║  No Windows, se pyaudio falhar:                              ║
║    pip install pipwin && pipwin install pyaudio              ║
║                                                              ║
║  API Groq  GRATUITA em: https://console.groq.com             ║
║  API Gemini GRATUITA em: https://aistudio.google.com         ║
╚══════════════════════════════════════════════════════════════╝
"""

from dependencies import checar_e_avisar
from app import App


def main():
    checar_e_avisar()
    app = App()
    app.run()


if __name__ == "__main__":
    main()
