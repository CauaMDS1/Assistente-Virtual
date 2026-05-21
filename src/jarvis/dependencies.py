"""
Gerenciamento de dependências opcionais do Jarvis.
Cada módulo é importado aqui e exporta flags de disponibilidade.
"""

# ── Interface Gráfica ──────────────────────────────────────────
import tkinter as tk
from tkinter import messagebox, simpledialog

try:
    import customtkinter as ctk
    CTK_AVAILABLE = True
except ImportError:
    ctk = None
    CTK_AVAILABLE = False

# ── Reconhecimento de Voz ──────────────────────────────────────
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    sr = None
    SR_AVAILABLE = False

# ── Síntese de Voz (fallback) ──────────────────────────────────
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    pyttsx3 = None
    TTS_AVAILABLE = False

# ── API Groq ───────────────────────────────────────────────────
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    Groq = None
    GROQ_AVAILABLE = False

# ── Pillow (captura de tela) ───────────────────────────────────
try:
    from PIL import ImageGrab
    PILLOW_AVAILABLE = True
except ImportError:
    ImageGrab = None
    PILLOW_AVAILABLE = False

# ── Selenium (controle do navegador) ──────────────────────────
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.action_chains import ActionChains
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    webdriver = ChromeOptions = ChromeService = By = Keys = None
    WebDriverWait = EC = ActionChains = ChromeDriverManager = None
    SELENIUM_AVAILABLE = False

# ── Edge TTS ───────────────────────────────────────────────────
try:
    import edge_tts
    import asyncio
    EDGE_TTS_AVAILABLE = True
except ImportError:
    edge_tts = None
    asyncio = None
    EDGE_TTS_AVAILABLE = False

# ── Pygame (reprodução de áudio) ───────────────────────────────
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except Exception:
    pygame = None
    PYGAME_AVAILABLE = False


def checar_e_avisar():
    """Exibe aviso no terminal para dependências críticas ausentes."""
    faltando = []
    if not SR_AVAILABLE:
        faltando.append("speechrecognition")
    if not TTS_AVAILABLE:
        faltando.append("pyttsx3")

    if faltando:
        print("=" * 55)
        print("  DEPENDÊNCIAS FALTANDO — instale com:")
        print(f"  pip install {' '.join(faltando)}")
        print("  pip install pyaudio customtkinter groq")
        print("=" * 55)
        print("  O app abrirá em modo texto enquanto isso.")
        print()
