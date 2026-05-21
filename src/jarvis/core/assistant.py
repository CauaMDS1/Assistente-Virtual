"""
Assistente principal do Jarvis.
Integra TTS, reconhecimento de voz, Groq e motor de comandos.
"""

import asyncio
import io
import base64
import json
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
from typing import Callable, Optional

from jarvis.commands.engine import MotorComandos
from jarvis.config.settings import (
    AMBIENT_NOISE_DURATION, EDGE_VOICE, ESTILO_RESPOSTA, GATILHOS_TELA,
    GROQ_MODELS_CHAT, GROQ_MODEL_VISAO, LISTEN_TIMEOUT_SECONDS,
    HISTORICO_FILE, MAX_HISTORICO, PALAVRA_ATIVACAO, PHRASE_TIME_LIMIT_SECONDS,
    ROTINAS, TTS_RATE, TTS_VOLUME,
    RECOGNIZER_ENERGY_THRESHOLD, RECOGNIZER_NON_SPEAKING_DURATION,
    RECOGNIZER_PAUSE_THRESHOLD, SYSTEM_PROMPT_CHAT, SYSTEM_PROMPT_VISAO,
)
from jarvis.dependencies import (
    EDGE_TTS_AVAILABLE, GROQ_AVAILABLE, PILLOW_AVAILABLE,
    PYGAME_AVAILABLE, SR_AVAILABLE, TTS_AVAILABLE,
    Groq, ImageGrab, edge_tts, pygame, pyttsx3, sr,
)
from jarvis.core.intent_router import RoteadorIntencao
from jarvis.memory.store import GerenciadorMemoria
from jarvis.core.text_utils import dividir_fala, limpar_para_tts, normalizar_comando
from jarvis.tools.actions import create_default_registry


class Assistente:
    """Núcleo do Jarvis: escuta, processa e responde."""

    def __init__(
        self,
        api_key: str = "",
        log_cb: Optional[Callable] = None,
        status_cb: Optional[Callable] = None,
        modo_sempre_ativo: bool = False,
        microfone_index: Optional[int] = None,
        tts_voice: str = EDGE_VOICE,
        tts_rate: str = TTS_RATE,
        tts_volume: str = TTS_VOLUME,
        estilo_resposta: str = ESTILO_RESPOSTA,
    ):
        self.api_key           = api_key
        self.log               = log_cb or print
        self.status            = status_cb or (lambda s: None)
        self.modo_sempre_ativo = modo_sempre_ativo
        self.ativo             = False
        self.microfone_index   = microfone_index
        self.tts_voice         = tts_voice
        self.tts_rate          = tts_rate
        self.tts_volume        = tts_volume
        self.estilo_resposta   = estilo_resposta

        self.motor   = MotorComandos(log_cb)
        self.memoria = GerenciadorMemoria(log_cb)
        self.roteador = RoteadorIntencao()
        self.tools = create_default_registry(self)

        self.historico: list = []
        self._historico_lock = threading.Lock()
        self._reconhecedor = self._criar_reconhecedor()
        self._parar_fala_event = threading.Event()
        self._tarefas: list[dict] = []
        self._ultima_acao: Optional[str] = None
        self._lembretes: list[threading.Timer] = []

        # Fila de TTS — thread dedicada para não travar a UI
        self._fila_tts = queue.Queue()
        self._thread_tts = threading.Thread(target=self._loop_tts, daemon=True)
        self._thread_tts.start()

        # Conecta ao Groq
        self.groq: Optional[Groq] = None
        if GROQ_AVAILABLE and api_key:
            try:
                self.groq = Groq(api_key=api_key)
                self.log("✓ Groq conectado! Conversa e visão de tela ativadas.", "sucesso")
            except Exception as exc:
                self.log(f"Não consegui conectar ao Groq: {exc}", "erro")

        # Avisos de dependências
        if EDGE_TTS_AVAILABLE:
            self.log("✓ Edge TTS ativo — voz Francisca pronta.", "sucesso")
        else:
            self.log("⚠ Edge TTS não instalado — usando voz local.", "sistema")

        if not PILLOW_AVAILABLE:
            self.log("⚠ Pillow não instalado — rode: pip install pillow", "erro")

    @staticmethod
    def listar_microfones() -> list[str]:
        if not SR_AVAILABLE:
            return []
        try:
            return sr.Microphone.list_microphone_names()
        except Exception:
            return []

    def _criar_reconhecedor(self):
        if not SR_AVAILABLE:
            return None
        reconhecedor = sr.Recognizer()
        reconhecedor.energy_threshold = RECOGNIZER_ENERGY_THRESHOLD
        reconhecedor.dynamic_energy_threshold = True
        reconhecedor.pause_threshold = RECOGNIZER_PAUSE_THRESHOLD
        reconhecedor.non_speaking_duration = RECOGNIZER_NON_SPEAKING_DURATION
        return reconhecedor

    # ── TTS ────────────────────────────────────────────────────

    def falar(self, texto: str):
        """Enfileira texto para síntese de voz."""
        texto = limpar_para_tts(texto)
        if not texto:
            return
        self.log(f"🔊 {texto}", "assistente")
        self._parar_fala_event.clear()
        for parte in dividir_fala(texto):
            self._fila_tts.put(parte)

    def parar_fala(self) -> str:
        """Interrompe a fala atual e limpa a fila."""
        self._parar_fala_event.set()
        try:
            while True:
                self._fila_tts.get_nowait()
        except queue.Empty:
            pass
        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        return "Fala interrompida."

    def _loop_tts(self):
        """Thread que consome a fila de TTS e reproduz o áudio."""
        while True:
            texto = self._fila_tts.get()
            if texto is None:
                break
            if self._parar_fala_event.is_set():
                continue
            self.status("🔊 Falando...")
            self._sintetizar(texto)
            if self.ativo:
                self.status("🟢 Aguardando...")

    def _sintetizar(self, texto: str):
        """Tenta Edge TTS primeiro; usa pyttsx3 como fallback."""
        # ── Edge TTS ──────────────────────────────────────────
        if EDGE_TTS_AVAILABLE:
            tmp_path = None
            try:
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                tmp.close()
                tmp_path = tmp.name

                async def _gerar():
                    comm = edge_tts.Communicate(
                        texto,
                        self.tts_voice,
                        rate=self.tts_rate,
                        volume=self.tts_volume,
                    )
                    await comm.save(tmp_path)

                asyncio.run(_gerar())

                if PYGAME_AVAILABLE:
                    pygame.mixer.music.load(tmp_path)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        if self._parar_fala_event.is_set():
                            pygame.mixer.music.stop()
                            break
                        time.sleep(0.05)
                    try:
                        pygame.mixer.music.unload()
                    except Exception:
                        pass
                else:
                    os.startfile(tmp_path)
                    time.sleep(3)
                return
            except Exception as exc:
                self.log(f"Erro Edge TTS: {exc}", "erro")
            finally:
                if tmp_path:
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass

        # ── pyttsx3 (fallback) ─────────────────────────────────
        if TTS_AVAILABLE:
            try:
                motor = pyttsx3.init()
                motor.setProperty("rate", self._converter_rate_pyttsx3())
                motor.setProperty("volume", self._converter_volume_pyttsx3())
                for v in motor.getProperty("voices"):
                    if "brazil" in v.id.lower() or "pt" in v.id.lower():
                        motor.setProperty("voice", v.id)
                        break
                motor.say(texto)
                motor.runAndWait()
                motor.stop()
                del motor
            except Exception as exc:
                self.log(f"Erro no TTS local: {exc}", "erro")

    def _converter_rate_pyttsx3(self) -> int:
        match = re.search(r"([+-]?\d+)", self.tts_rate or "")
        ajuste = int(match.group(1)) if match else 0
        return max(80, min(260, 175 + ajuste))

    def _converter_volume_pyttsx3(self) -> float:
        match = re.search(r"([+-]?\d+)", self.tts_volume or "")
        ajuste = int(match.group(1)) if match else 0
        return max(0.0, min(1.0, 1.0 + (ajuste / 100)))

    # ── Reconhecimento de voz ──────────────────────────────────

    def ouvir_uma_vez(self) -> str:
        """Captura um comando de voz e retorna como texto."""
        if not SR_AVAILABLE or not self._reconhecedor:
            return ""
        r = self._reconhecedor
        try:
            with sr.Microphone(device_index=self.microfone_index) as source:
                self.status("🎙️ Ouvindo...")
                r.adjust_for_ambient_noise(source, duration=AMBIENT_NOISE_DURATION)
                audio = r.listen(
                    source,
                    timeout=LISTEN_TIMEOUT_SECONDS,
                    phrase_time_limit=PHRASE_TIME_LIMIT_SECONDS,
                )
            self.status("⚙️ Processando...")
            return r.recognize_google(audio, language="pt-BR")
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as exc:
            self.log(f"Erro ao ouvir: {exc}", "erro")
            return ""

    def calibrar_microfone(self) -> str:
        if not SR_AVAILABLE or not self._reconhecedor:
            return "Reconhecimento de voz não está disponível."
        try:
            with sr.Microphone(device_index=self.microfone_index) as source:
                self.status("🎙️ Calibrando...")
                self._reconhecedor.adjust_for_ambient_noise(source, duration=1.5)
            energia = int(self._reconhecedor.energy_threshold)
            return f"Microfone calibrado. Sensibilidade ajustada para {energia}."
        except Exception as exc:
            return f"Não consegui calibrar o microfone: {exc}"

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
                prompt += f"O usuário perguntou: {pergunta}"
            else:
                prompt += "Descreva o que está rolando na tela e dê um conselho útil."

            resposta = self.groq.chat.completions.create(
                model=GROQ_MODEL_VISAO,
                max_tokens=500,
                temperature=0.35,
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

    def analisar_tela_e_falar(self, texto: str):
        """Executa análise de tela em thread separada e fala o resultado."""
        self.falar("Deixa eu dar uma olhada na sua tela.")
        resposta = self.analisar_tela(texto)
        self._registrar_historico(texto, resposta)
        self.falar(resposta)

    def _analisar_e_falar(self, texto: str):
        """Compatibilidade com chamadas antigas."""
        self.analisar_tela_e_falar(texto)

    # ── Consulta ao Groq ───────────────────────────────────────

    def _consultar_groq(self, texto: str) -> str:
        if not self.groq:
            return "O Groq não está configurado. Cole sua API key ou configure GROQ_API_KEY."
        ultimo_erro = None
        try:
            system_prompt = (
                SYSTEM_PROMPT_CHAT
                + self._prompt_modo()
                + self.memoria.contexto_para_prompt()
            )

            mensagens = [{"role": "system", "content": system_prompt}]
            with self._historico_lock:
                mensagens += self.historico[-(MAX_HISTORICO):]
            mensagens.append({"role": "user", "content": texto})

            for modelo in GROQ_MODELS_CHAT:
                try:
                    chat = self.groq.chat.completions.create(
                        model=modelo,
                        max_tokens=700,
                        temperature=0.65,
                        top_p=0.9,
                        messages=mensagens,
                    )
                    return chat.choices[0].message.content.strip()
                except Exception as exc:
                    ultimo_erro = exc
                    self.log(f"Modelo Groq indisponível ({modelo}): {exc}", "erro")
        except Exception as exc:
            ultimo_erro = exc
        return f"Erro no Groq: {str(ultimo_erro)[:120]}"

    def _prompt_modo(self) -> str:
        return f"\n\nModo de resposta atual: {self.estilo_resposta}."

    def _registrar_tarefa(self, acao: str, resultado: str):
        item = {
            "hora": time.strftime("%H:%M:%S"),
            "acao": acao,
            "resultado": resultado,
        }
        self._tarefas.append(item)
        self._tarefas = self._tarefas[-20:]
        self._ultima_acao = acao

    def _resumo_tarefas(self) -> str:
        if not self._tarefas:
            return "Ainda não executei nenhuma ação nesta sessão."
        linhas = [
            f"{item['hora']} - {item['acao']}: {item['resultado'][:90]}"
            for item in self._tarefas[-6:]
        ]
        return "Últimas ações: " + "; ".join(linhas)

    def _exportar_historico(self) -> str:
        with self._historico_lock:
            mensagens = list(self.historico)
        if not mensagens:
            return "Ainda não há conversa para exportar."
        linhas = []
        for msg in mensagens:
            papel = "Você" if msg.get("role") == "user" else "Jarvis"
            linhas.append(f"{papel}: {msg.get('content', '')}")
        try:
            with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
                f.write("\n\n".join(linhas))
        except OSError as exc:
            return f"Não consegui salvar o histórico: {exc}"
        return f"Histórico salvo em {HISTORICO_FILE}."

    def _definir_modo(self, modo: str) -> str:
        self.estilo_resposta = modo
        nomes = {
            "normal": "normal",
            "curto": "curto",
            "detalhado": "detalhado",
            "professor": "professor",
            "tecnico": "técnico",
            "casual": "casual",
            "programacao": "programação",
            "produtividade": "produtividade",
            "leitura": "leitura",
            "estudo": "estudo",
            "reuniao": "reunião",
            "aula": "aula",
        }
        return f"Modo {nomes.get(modo, modo)} ativado."

    def _executar_rotina(self, nome: str) -> str:
        rotina = ROTINAS.get(nome)
        if not rotina:
            return "Não conheço essa rotina ainda."
        resultados = []
        for app in rotina.get("apps", []):
            resultados.append(self.motor.executar(f"abrir {app}") or f"Não achei {app}.")
        for site in rotina.get("sites", []):
            resultados.append(self.motor.executar(f"abrir {site}") or f"Não achei {site}.")
        return rotina.get("mensagem", "Rotina iniciada.") + " " + " ".join(resultados[:3])

    def _resumir_texto_com_groq(self, titulo: str, texto: str, objetivo: str) -> str:
        if not texto:
            return "Não encontrei texto suficiente para resumir."
        prompt = (
            f"{objetivo}\n"
            f"Título ou contexto: {titulo}\n"
            "Responda em português brasileiro, com clareza e foco prático. "
            "Como será falado em voz alta, seja direto.\n\n"
            f"Conteúdo:\n{texto[:6500]}"
        )
        return self._consultar_groq(prompt)

    def _ler_pagina(self, resumir: bool = False, explicar: bool = False) -> str:
        dados = self.motor.navegador.dados_pagina_atual(limite=7000)
        if "erro" in dados:
            return dados["erro"]
        texto = dados.get("texto", "")
        titulo = dados.get("titulo", "Página atual")
        if not texto:
            return "Não encontrei texto legível nessa página."
        if explicar:
            return self._resumir_texto_com_groq(
                titulo,
                texto,
                "Explique a página atual como se eu estivesse vendo isso pela primeira vez.",
            )
        if resumir:
            return self._resumir_texto_com_groq(
                titulo,
                texto,
                "Resuma a página atual em pontos úteis e diga o próximo passo recomendado.",
            )
        return limpar_para_tts(f"{titulo}. {texto}", limite=1400)

    def _pesquisa_inteligente(self, consulta: str) -> str:
        if not consulta:
            return "Me diga o que você quer pesquisar."
        self.status("⚙️ Pesquisando...")
        resultados = self.motor.navegador.pesquisar_google_resultados(consulta, limite=5)
        if not resultados:
            return self.motor.navegador.pesquisar_google(consulta)

        texto_resultados = "\n".join(
            f"{i + 1}. {r.get('titulo', '')}\nURL: {r.get('url', '')}\nTrecho: {r.get('trecho', '')}"
            for i, r in enumerate(resultados)
        )
        prompt = (
            f"Pesquisei no Google por: {consulta}\n\n"
            f"Resultados visíveis:\n{texto_resultados}\n\n"
            "Faça uma síntese útil, compare os resultados quando possível e recomende o próximo passo. "
            "Não invente além dos trechos disponíveis; diga quando seria preciso abrir fontes."
        )
        return self._consultar_groq(prompt)

    def _pesquisar_abrir_primeiro_e_resumir(self, consulta: str) -> str:
        resultados = self.motor.navegador.pesquisar_google_resultados(consulta, limite=3)
        if not resultados:
            return self.motor.navegador.pesquisar_google(consulta)
        self.motor.navegador.abrir_resultado_google(1)
        time.sleep(1.5)
        dados = self.motor.navegador.dados_pagina_atual(limite=7000)
        if "erro" in dados:
            return dados["erro"]
        return self._resumir_texto_com_groq(
            dados.get("titulo", consulta),
            dados.get("texto", ""),
            "Abri o primeiro resultado da pesquisa. Resuma o conteúdo e diga se parece uma boa fonte.",
        )

    def _criar_lembrete(self, texto: str) -> str:
        match = re.search(r"em\s+(\d+)\s*(segundos?|minutos?|horas?)", texto.lower())
        if not match:
            return "Consigo criar lembretes simples. Exemplo: me lembra em 10 minutos de beber água."
        quantidade = int(match.group(1))
        unidade = match.group(2)
        multiplicador = 1 if unidade.startswith("segundo") else 60 if unidade.startswith("minuto") else 3600
        segundos = quantidade * multiplicador
        mensagem = re.sub(r".*?(?:de|para)\s+", "", texto, flags=re.I).strip()
        if not mensagem or mensagem == texto.strip():
            mensagem = "lembrete"

        def _avisar():
            self.falar(f"Lembrete: {mensagem}")

        timer = threading.Timer(segundos, _avisar)
        timer.daemon = True
        timer.start()
        self._lembretes.append(timer)
        return f"Lembrete criado para daqui a {quantidade} {unidade}."

    def _ler_clipboard(self) -> str:
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            texto = (proc.stdout or "").strip()
        except Exception as exc:
            return f"Não consegui ler a área de transferência: {exc}"
        if not texto:
            return "A área de transferência está vazia."
        return limpar_para_tts(texto, limite=1800)

    def _executar_intencao(self, comando: str) -> Optional[str]:
        comando_norm = normalizar_comando(comando)
        if "confirmar ação" in comando_norm or "confirmar acao" in comando_norm:
            return self.tools.confirm_pending()
        if "cancelar ação" in comando_norm or "cancelar acao" in comando_norm:
            return self.tools.cancel_pending()

        deterministic = self._executar_ferramenta_deterministica(comando, comando_norm)
        if deterministic is not None:
            return deterministic

        intencao = self.roteador.classificar(comando)

        if intencao.nome == "parar_fala":
            return self.parar_fala()
        if intencao.nome == "calibrar_microfone":
            return self.calibrar_microfone()
        if intencao.nome == "modo":
            return self._definir_modo(intencao.argumento)
        if intencao.nome == "rotina":
            return self._executar_rotina(intencao.argumento)
        if intencao.nome == "historico_tarefas":
            return self._resumo_tarefas()
        if intencao.nome == "exportar_historico":
            return self._exportar_historico()
        if intencao.nome == "repetir_ultima":
            if not self._ultima_acao:
                return "Ainda não tenho uma última ação para repetir."
            return self.motor.executar(self._ultima_acao) or self._consultar_groq(self._ultima_acao)
        if intencao.nome == "ler_pagina":
            return self._ler_pagina()
        if intencao.nome == "ler_clipboard":
            return self._ler_clipboard()
        if intencao.nome == "resumir_pagina":
            return self._ler_pagina(resumir=True)
        if intencao.nome == "explicar_pagina":
            return self._ler_pagina(explicar=True)
        if intencao.nome == "pesquisa_inteligente":
            return self._pesquisa_inteligente(intencao.argumento)
        if intencao.nome == "pesquisa_abrir_primeiro":
            return self._pesquisar_abrir_primeiro_e_resumir(intencao.argumento)
        if intencao.nome == "comparar_pesquisa":
            return self._pesquisa_inteligente(intencao.argumento)
        if intencao.nome == "lembrete":
            return self._criar_lembrete(intencao.argumento)
        return None

    def _executar_ferramenta_deterministica(self, comando: str, comando_norm: str) -> Optional[str]:
        """Mapeia comandos comuns para ferramentas auditáveis sem depender da IA."""
        patterns = [
            (r"^(?:localizar|encontrar|procurar) arquivo (.+)", "find_file", "query"),
            (r"^resumir arquivo (.+)", "summarize_file", "query"),
            (r"^abrir arquivo (.+)", "open_file", "path"),
            (r"^fechar programa (.+)", "close_app", "app"),
            (r"^encerrar programa (.+)", "close_app", "app"),
            (r"^ler nota (.+)", "read_note", "title"),
        ]
        for pattern, tool, arg_name in patterns:
            match = re.search(pattern, comando_norm)
            if match:
                return self.tools.execute(tool, {arg_name: match.group(1).strip()})

        match = re.search(r"^renomear arquivo (.+?) para (.+)$", comando, flags=re.I)
        if match:
            return self.tools.execute(
                "rename_file",
                {"path": match.group(1).strip(), "new_name": match.group(2).strip()},
            )

        match = re.search(r"^mover arquivo (.+?) para (.+)$", comando, flags=re.I)
        if match:
            return self.tools.execute(
                "move_file",
                {"path": match.group(1).strip(), "target_dir": match.group(2).strip()},
            )

        match = re.search(r"^criar nota (.+?)(?::| com conteudo | com conteúdo )(.+)$", comando, flags=re.I)
        if match:
            return self.tools.execute(
                "create_note",
                {"title": match.group(1).strip(), "content": match.group(2).strip()},
            )

        if "listar notas" in comando_norm:
            return self.tools.execute("list_notes", {})
        if any(p in comando_norm for p in ["o que voce sabe sobre mim", "listar memoria", "mostrar memoria"]):
            return self.tools.execute("memory_list", {})
        match = re.search(r"^(?:buscar|procurar|pesquisar) memoria (.+)$", comando_norm)
        if match:
            return self.tools.execute("memory_search", {"query": match.group(1).strip()})
        match = re.search(r"^(?:esqueca|esquecer|apague da memoria) (.+)$", comando_norm)
        if match:
            return self.tools.execute("memory_forget", {"query": match.group(1).strip()})
        if comando_norm.startswith(("memorize ", "memoriza ", "lembre que ", "salve na memoria ")):
            return self.tools.execute("memory_add", {"text": comando})
        match = re.search(r"^criar evento (.+?)(?: em | para | no dia )(.*)$", comando, flags=re.I)
        if match:
            return self.tools.execute(
                "create_event",
                {"title": match.group(1).strip(), "when": match.group(2).strip()},
            )
        if any(p in comando_norm for p in ["listar agenda", "mostrar agenda", "agenda local"]):
            return self.tools.execute("list_events", {})
        match = re.search(r"^(?:clicar|clique) (?:em )?(.+)$", comando_norm)
        if match:
            return self.tools.execute("browser_click", {"text": match.group(1).strip()})
        match = re.search(r"^preencher (.+?) com (.+)$", comando, flags=re.I)
        if match:
            return self.tools.execute(
                "browser_fill",
                {"field": match.group(1).strip(), "value": match.group(2).strip()},
            )
        if any(p in comando_norm for p in ["analisar projeto", "modo programacao analisar projeto", "resumo do projeto"]):
            return self.tools.execute("analyze_project", {})
        if "bloquear tela" in comando_norm:
            return self.tools.execute("lock_screen", {})
        if "desligar computador" in comando_norm:
            return self.tools.execute("shutdown", {})
        if "reiniciar computador" in comando_norm:
            return self.tools.execute("restart", {})
        return None

    def _planejar_ferramenta_com_ia(self, comando: str) -> Optional[dict]:
        if not self.groq:
            return None
        prompt = (
            "Você é um roteador de ferramentas para um assistente local. "
            "Responda SOMENTE JSON válido, sem markdown.\n"
            "Se o pedido for conversa normal ou dúvida que não exige ação local, responda "
            '{"tool":"no_tool","args":{}}.\n'
            "Ferramentas disponíveis:\n"
            f"{self.tools.describe_for_prompt()}\n\n"
            "Regras:\n"
            "- Nunca invente uma ferramenta que não está na lista.\n"
            "- Para arquivos, use path quando o usuário der caminho; use query para busca por nome.\n"
            "- Para notas, use title e content.\n"
            "- Para pesquisa, use query.\n"
            "- Para abrir site, use site ou url.\n"
            "- Para abrir app, use app.\n"
            "- Para memória, use text.\n\n"
            f"Pedido do usuário: {comando}"
        )
        try:
            chat = self.groq.chat.completions.create(
                model=GROQ_MODELS_CHAT[-1],
                max_tokens=250,
                temperature=0,
                messages=[{"role": "user", "content": prompt}],
            )
            content = chat.choices[0].message.content.strip()
            match = re.search(r"\{.*\}", content, flags=re.S)
            if not match:
                return None
            data = json.loads(match.group(0))
            if not isinstance(data, dict):
                return None
            return data
        except Exception as exc:
            self.log(f"Erro ao planejar ferramenta: {exc}", "erro")
            return None

    def _executar_ferramenta_planejada(self, comando: str) -> Optional[str]:
        plano = self._planejar_ferramenta_com_ia(comando)
        if not plano:
            return None
        tool = str(plano.get("tool", "no_tool"))
        if tool == "no_tool":
            return None
        args = plano.get("args", {})
        if not isinstance(args, dict):
            args = {}
        return self.tools.execute(tool, args)

    # ── Processamento central ──────────────────────────────────

    def _registrar_historico(self, usuario: str, assistente: str):
        with self._historico_lock:
            self.historico.append({"role": "user",      "content": usuario})
            self.historico.append({"role": "assistant", "content": assistente})
            if len(self.historico) > MAX_HISTORICO * 2:
                self.historico = self.historico[-(MAX_HISTORICO * 2):]

    def _extrair_comando_ativo(self, texto: str) -> Optional[str]:
        texto = texto.strip()
        if self.modo_sempre_ativo:
            return texto

        texto_lower = texto.lower()
        pos = texto_lower.find(PALAVRA_ATIVACAO)
        if pos < 0:
            return None

        inicio = pos + len(PALAVRA_ATIVACAO)
        comando = texto[inicio:].lstrip(" ,.;:-")
        return comando.strip()

    def processar(self, texto: str):
        """Pipeline completo: valida ativação → comando local → Groq → TTS."""
        comando = self._extrair_comando_ativo(texto)
        if comando is None:
            return
        if not comando:
            self.falar("Tô ouvindo. Manda o comando completo.")
            return

        self.log(f"🗣️ Você disse: {comando}", "usuario")
        self.status("⚙️ Pensando...")

        t = comando.lower()

        # Limpar memória
        if any(p in t for p in ["apagar memória", "limpar memória", "esquecer tudo"]):
            self.memoria.limpar()
            with self._historico_lock:
                self.historico = []
            self.falar("Memória apagada, mano. Começando do zero.")
            return

        resposta_intencao = self._executar_intencao(comando)
        if resposta_intencao is not None:
            self._registrar_historico(comando, resposta_intencao)
            self._registrar_tarefa(comando, resposta_intencao)
            self.memoria.tentar_extrair(comando)
            self.falar(resposta_intencao)
            return

        # Análise de tela
        if any(g in t for g in GATILHOS_TELA):
            self.log("👁️ Analisando tela...", "sistema")
            threading.Thread(
                target=self.analisar_tela_e_falar, args=(comando,), daemon=True
            ).start()
            return

        # Tenta comando local
        resposta = self.motor.executar(comando)

        # Se não reconheceu, consulta Groq
        if resposta is None:
            resposta = self._executar_ferramenta_planejada(comando)
            if resposta is None and self.groq:
                resposta = self._consultar_groq(comando)
            else:
                resposta = resposta or "Não entendi o comando. Tenta outra coisa aí."
        else:
            self._registrar_tarefa(comando, resposta)

        self._registrar_historico(comando, resposta)
        self.memoria.tentar_extrair(comando)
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
        return self.memoria.listar_fatos()

    def limpar_memoria(self):
        self.memoria.limpar()
        with self._historico_lock:
            self.historico = []

    def encerrar(self):
        """Para loops em segundo plano e libera recursos."""
        self.parar_escuta()
        self._fila_tts.put(None)
        try:
            self._thread_tts.join(timeout=1)
        except RuntimeError:
            pass
        try:
            self.motor.navegador.fechar_navegador()
        except Exception:
            pass
