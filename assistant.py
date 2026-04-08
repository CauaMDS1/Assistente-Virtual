"""
Assistente principal do Jarvis.
Integra TTS, reconhecimento de voz, Groq e motor de comandos.
"""

import asyncio
import io
import base64
import os
import queue
import tempfile
import threading
import time
from typing import Callable, Optional

from commands import MotorComandos
from config import (
    EDGE_VOICE, GATILHOS_TELA, GROQ_MODEL_CHAT,
    GROQ_MODEL_VISAO, MAX_HISTORICO, PALAVRA_ATIVACAO,
    SYSTEM_PROMPT_CHAT, SYSTEM_PROMPT_VISAO,
)
from dependencies import (
    EDGE_TTS_AVAILABLE, GROQ_AVAILABLE, PILLOW_AVAILABLE,
    PYGAME_AVAILABLE, SR_AVAILABLE, TTS_AVAILABLE,
    Groq, ImageGrab, edge_tts, pygame, pyttsx3, sr,
)
from memory import GerenciadorMemoria


class Assistente:
    """Núcleo do Jarvis: escuta, processa e responde."""

    def __init__(
        self,
        api_key: str = "",
        log_cb: Optional[Callable] = None,
        status_cb: Optional[Callable] = None,
        modo_sempre_ativo: bool = False,
    ):
        self.api_key           = api_key
        self.log               = log_cb or print
        self.status            = status_cb or (lambda s: None)
        self.modo_sempre_ativo = modo_sempre_ativo
        self.ativo             = False

        self.motor   = MotorComandos(log_cb)
        self.memoria = GerenciadorMemoria(log_cb)

        self.historico: list = []

        # Fila de TTS — thread dedicada para não travar a UI
        self._fila_tts = queue.Queue()
        threading.Thread(target=self._loop_tts, daemon=True).start()

        # Conecta ao Groq
        self.groq: Optional[Groq] = None
        if GROQ_AVAILABLE and api_key:
            try:
                self.groq = Groq(api_key=api_key)
                self.log("✓ Groq conectado! Conversa e visão de tela ativadas.", "sucesso")
            except Exception:
                pass

        # Avisos de dependências
        if EDGE_TTS_AVAILABLE:
            self.log("✓ Edge TTS ativo — voz Francisca pronta.", "sucesso")
        else:
            self.log("⚠ Edge TTS não instalado — usando voz local.", "sistema")

        if not PILLOW_AVAILABLE:
            self.log("⚠ Pillow não instalado — rode: pip install pillow", "erro")

    # ── TTS ────────────────────────────────────────────────────

    def falar(self, texto: str):
        """Enfileira texto para síntese de voz."""
        self.log(f"🔊 {texto}", "assistente")
        self._fila_tts.put(texto)

    def _loop_tts(self):
        """Thread que consome a fila de TTS e reproduz o áudio."""
        while True:
            texto = self._fila_tts.get()
            if texto is None:
                break
            self._sintetizar(texto)

    def _sintetizar(self, texto: str):
        """Tenta Edge TTS primeiro; usa pyttsx3 como fallback."""
        # ── Edge TTS ──────────────────────────────────────────
        if EDGE_TTS_AVAILABLE:
            try:
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                tmp.close()
                tmp_path = tmp.name

                async def _gerar():
                    comm = edge_tts.Communicate(texto, EDGE_VOICE, rate="+5%")
                    await comm.save(tmp_path)

                asyncio.run(_gerar())

                if PYGAME_AVAILABLE:
                    pygame.mixer.music.load(tmp_path)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.05)
                else:
                    os.startfile(tmp_path)
                    time.sleep(3)

                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
                return
            except Exception as exc:
                self.log(f"Erro Edge TTS: {exc}", "erro")

        # ── pyttsx3 (fallback) ─────────────────────────────────
        if TTS_AVAILABLE:
            try:
                motor = pyttsx3.init()
                motor.setProperty("rate", 175)
                for v in motor.getProperty("voices"):
                    if "brazil" in v.id.lower() or "pt" in v.id.lower():
                        motor.setProperty("voice", v.id)
                        break
                motor.say(texto)
                motor.runAndWait()
                motor.stop()
                del motor
            except Exception:
                pass

    # ── Reconhecimento de voz ──────────────────────────────────

    def ouvir_uma_vez(self) -> str:
        """Captura um comando de voz e retorna como texto."""
        if not SR_AVAILABLE:
            return ""
        r = sr.Recognizer()
        r.energy_threshold        = 300
        r.dynamic_energy_threshold = True
        try:
            with sr.Microphone() as source:
                self.status("🎙️ Ouvindo...")
                r.adjust_for_ambient_noise(source, duration=0.5)
                audio = r.listen(source, timeout=5, phrase_time_limit=8)
            self.status("⚙️ Processando...")
            return r.recognize_google(audio, language="pt-BR")
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as exc:
            self.log(f"Erro ao ouvir: {exc}", "erro")
            return ""

    # ── Análise de tela ────────────────────────────────────────

    def analisar_tela(self, pergunta: str = "") -> str:
        """Captura a tela e envia para análise via Groq Vision."""
        if not self.groq:
            return "O Groq não tá configurado. Cola a API Key na interface."
        if not PILLOW_AVAILABLE:
            return "Pillow não instalado. Rode: pip install pillow"
        try:
            self.status("📸 Capturando tela...")
            screenshot = ImageGrab.grab()
            screenshot.thumbnail((1280, 720))

            buf = io.BytesIO()
            screenshot.save(buf, format="JPEG", quality=80)
            buf.seek(0)
            img_b64 = base64.b64encode(buf.read()).decode("utf-8")

            prompt = SYSTEM_PROMPT_VISAO
            if pergunta and pergunta not in ["analisa minha tela", "tela"]:
                prompt += f"O usuario perguntou: {pergunta}"
            else:
                prompt += "Descreva o que está rolando na tela e dê um conselho útil."

            resposta = self.groq.chat.completions.create(
                model=GROQ_MODEL_VISAO,
                max_tokens=300,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text",      "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    ],
                }],
            )
            return resposta.choices[0].message.content.strip()
        except Exception as exc:
            return f"Deu ruim ao analisar a tela: {str(exc)[:120]}"

    def _analisar_e_falar(self, texto: str):
        """Executa análise de tela em thread separada e fala o resultado."""
        self.falar("Deixa eu dar uma olhada na sua tela.")
        resposta = self.analisar_tela(texto)
        self._registrar_historico(texto, resposta)
        self.falar(resposta)

    # ── Consulta ao Groq ───────────────────────────────────────

    def _consultar_groq(self, texto: str) -> str:
        try:
            system_prompt = SYSTEM_PROMPT_CHAT + self.memoria.contexto_para_prompt()

            mensagens = [{"role": "system", "content": system_prompt}]
            mensagens += self.historico[-(MAX_HISTORICO):]
            mensagens.append({"role": "user", "content": texto})

            chat = self.groq.chat.completions.create(
                model=GROQ_MODEL_CHAT,
                max_tokens=400,
                messages=mensagens,
            )
            return chat.choices[0].message.content
        except Exception as exc:
            return f"Erro no Groq: {str(exc)[:80]}"

    # ── Processamento central ──────────────────────────────────

    def _registrar_historico(self, usuario: str, assistente: str):
        self.historico.append({"role": "user",      "content": usuario})
        self.historico.append({"role": "assistant", "content": assistente})
        if len(self.historico) > MAX_HISTORICO * 2:
            self.historico = self.historico[-(MAX_HISTORICO * 2):]

    def processar(self, texto: str):
        """Pipeline completo: valida ativação → comando local → Groq → TTS."""
        self.log(f"🗣️ Você disse: {texto}", "usuario")

        t = texto.lower()

        # Verifica palavra de ativação
        if not self.modo_sempre_ativo and PALAVRA_ATIVACAO not in t:
            return

        # Limpar memória
        if any(p in t for p in ["apagar memória", "limpar memória", "esquecer tudo"]):
            self.memoria.limpar()
            self.historico = []
            self.falar("Memória apagada, mano. Começando do zero.")
            return

        # Análise de tela
        if any(g in t for g in GATILHOS_TELA):
            self.log("👁️ Analisando tela...", "sistema")
            threading.Thread(
                target=self._analisar_e_falar, args=(texto,), daemon=True
            ).start()
            return

        # Tenta comando local
        resposta = self.motor.executar(texto)

        # Se não reconheceu, consulta Groq
        if resposta is None:
            if self.groq:
                resposta = self._consultar_groq(texto)
            else:
                resposta = "Não entendi o comando. Tenta outra coisa aí."

        self._registrar_historico(texto, resposta)
        self.memoria.tentar_extrair(texto)
        self.falar(resposta)

    # ── Loop de escuta contínua ────────────────────────────────

    def iniciar_escuta(self):
        """Inicia o loop de escuta em thread separada."""
        self.ativo = True
        threading.Thread(target=self._loop_escuta, daemon=True).start()

    def parar_escuta(self):
        self.ativo = False
        self.status("⏹️ Parado")

    def _loop_escuta(self):
        self.status("🟢 Aguardando...")
        while self.ativo:
            texto = self.ouvir_uma_vez()
            if texto:
                self.processar(texto)
            if self.ativo:
                self.status("🟢 Aguardando...")
            time.sleep(0.1)

    # ── Memória (acesso externo) ───────────────────────────────

    @property
    def fatos(self):
        return self.memoria.fatos

    def limpar_memoria(self):
        self.memoria.limpar()
        self.historico = []
