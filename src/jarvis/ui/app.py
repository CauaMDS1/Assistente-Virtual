"""
Interface gráfica em abas do Jarvis.
"""

import datetime
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Optional

from jarvis.config.settings import (
    AUDIT_FILE, COR_ACENTO, COR_ACENTO2, COR_ASSIST, COR_BG,
    COR_BORDA, COR_ERRO, COR_MUTED, COR_PAINEL, COR_SUCESSO,
    COR_TEXTO, COR_USUARIO, EDGE_VOICE, ESTILO_RESPOSTA, FONTE_BTN,
    FONTE_MONO, FONTE_SMALL, FONTE_STATUS, FONTE_TITULO, MEMORIA_FILE,
    TTS_RATE, TTS_VOLUME,
)
from jarvis.config.secure_config import (
    ENV_GROQ_API_KEY, KEYRING_AVAILABLE, carregar_api_key,
    carregar_config, salvar_api_key, salvar_config,
)
from jarvis.core.assistant import Assistente
from jarvis.dependencies import (
    CTK_AVAILABLE, EDGE_TTS_AVAILABLE, GROQ_AVAILABLE, PILLOW_AVAILABLE,
    SR_AVAILABLE, ctk,
)


class App:
    """Janela principal do Assistente de Voz IA."""

    def __init__(self):
        self._criar_janela()

        self.assistente: Optional[Assistente] = None
        self._api_key = tk.StringVar()
        self._sempre_ativo = tk.BooleanVar(value=False)
        self._lembrar_key = tk.BooleanVar(value=False)
        self._microfone = tk.StringVar(value="Padrão")
        self._voz = tk.StringVar(value=EDGE_VOICE)
        self._modo_resposta = tk.StringVar(value=ESTILO_RESPOSTA)
        self._velocidade = tk.IntVar(value=self._parse_percent(TTS_RATE))
        self._volume = tk.IntVar(value=self._parse_percent(TTS_VOLUME))
        self._acao_texto = tk.StringVar()
        self._nota_titulo = tk.StringVar(value="nota")
        self._escutando = False
        self._microfones_disponiveis = ["Padrão"]

        self._construir_ui()
        self._carregar_config()

    # ── Base ──────────────────────────────────────────────────

    def _criar_janela(self):
        if CTK_AVAILABLE:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("dark-blue")
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()

        self.root.title("Assistente de Voz IA — Jarvis")
        self.root.geometry("1180x780")
        self.root.configure(bg=COR_BG)
        self.root.resizable(True, True)
        self.root.minsize(960, 640)
        self.root.protocol("WM_DELETE_WINDOW", self._fechar)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook", background=COR_BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=COR_PAINEL,
            foreground=COR_TEXTO,
            padding=(14, 8),
            font=FONTE_SMALL,
        )
        style.map("TNotebook.Tab", background=[("selected", COR_BORDA)])

    def _construir_ui(self):
        root = self.root

        header = tk.Frame(root, bg=COR_BG)
        header.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(
            header, text="◈ JARVIS",
            font=FONTE_TITULO, bg=COR_BG, fg=COR_ACENTO,
        ).pack(side="left")
        self.lbl_status = tk.Label(
            header, text="● OFFLINE",
            font=FONTE_STATUS, bg=COR_BG, fg=COR_MUTED,
        )
        self.lbl_status.pack(side="right")

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        self.tab_chat = self._tab("Chat")
        self.tab_acoes = self._tab("Ações")
        self.tab_memoria = self._tab("Memória")
        self.tab_config = self._tab("Configurações")
        self.tab_comandos = self._tab("Comandos")
        self.tab_seg = self._tab("Segurança")

        self._montar_chat()
        self._montar_acoes()
        self._montar_memoria()
        self._montar_config()
        self._montar_comandos()
        self._montar_seguranca()

        self._log("Sistema iniciado. Use texto, voz ou a aba Ações.", "sistema")
        self._log("Diga 'Jarvis, [comando]' ou ative Sempre ativo.", "sistema")
        if not SR_AVAILABLE:
            self._log("⚠ speech_recognition não instalado — só modo texto.", "erro")
        if not EDGE_TTS_AVAILABLE:
            self._log("⚠ edge-tts não instalado — usando voz local.", "erro")
        if not GROQ_AVAILABLE:
            self._log("⚠ groq não instalado — respostas IA desativadas.", "erro")
        if not PILLOW_AVAILABLE:
            self._log("⚠ pillow não instalado — visão de tela indisponível.", "erro")
        if not KEYRING_AVAILABLE:
            self._log("⚠ keyring não instalado — API key não será salva.", "sistema")

    def _tab(self, titulo: str) -> tk.Frame:
        frame = tk.Frame(self.tabs, bg=COR_BG)
        self.tabs.add(frame, text=titulo)
        return frame

    # ── Abas ──────────────────────────────────────────────────

    def _montar_chat(self):
        log_frame = tk.Frame(self.tab_chat, bg=COR_PAINEL)
        log_frame.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(
            log_frame, text="  CONVERSA E LOG",
            font=FONTE_SMALL, bg=COR_PAINEL, fg=COR_MUTED, anchor="w",
        ).pack(fill="x")

        self.txt_log = tk.Text(
            log_frame,
            bg=COR_PAINEL, fg=COR_TEXTO,
            font=FONTE_MONO, relief="flat", bd=0,
            wrap="word", state="disabled", cursor="arrow",
            selectbackground=COR_ACENTO, selectforeground=COR_BG,
            padx=12, pady=8,
        )
        self.txt_log.pack(fill="both", expand=True, side="left")

        sb = tk.Scrollbar(log_frame, command=self.txt_log.yview)
        sb.pack(side="right", fill="y")
        self.txt_log.configure(yscrollcommand=sb.set)
        self.txt_log.tag_config("usuario", foreground=COR_USUARIO)
        self.txt_log.tag_config("assistente", foreground=COR_ASSIST)
        self.txt_log.tag_config("sistema", foreground=COR_MUTED)
        self.txt_log.tag_config("erro", foreground=COR_ERRO)
        self.txt_log.tag_config("sucesso", foreground=COR_SUCESSO)

        input_frame = tk.Frame(self.tab_chat, bg=COR_BG)
        input_frame.pack(fill="x", padx=12, pady=(0, 8))
        self.entry_cmd = tk.Entry(
            input_frame,
            bg="#111111", fg=COR_TEXTO, insertbackground=COR_ACENTO,
            relief="flat", font=FONTE_MONO, bd=0,
        )
        self.entry_cmd.pack(side="left", fill="x", expand=True, ipady=7)
        self.entry_cmd.bind("<Return>", self._enviar_texto)
        self._btn(input_frame, "ENVIAR", self._enviar_texto, w=90, primario=True).pack(side="right", padx=(8, 0))

        bar = tk.Frame(self.tab_chat, bg=COR_BG)
        bar.pack(fill="x", padx=12, pady=(0, 12))
        self.btn_mic = self._btn(bar, "▶ INICIAR ESCUTA", self._toggle_escuta, w=170, primario=True)
        self.btn_mic.pack(side="left")
        self._btn(bar, "PARAR FALA", self._parar_fala, w=120).pack(side="left", padx=8)
        self._btn(bar, "ANALISAR TELA", self._analisar_tela_btn, w=140).pack(side="left")
        self._btn(bar, "LER PÁGINA", self._ler_pagina_btn, w=120).pack(side="left", padx=8)
        self._btn(bar, "RESUMIR", self._resumir_pagina_btn, w=100).pack(side="left")
        self._btn(bar, "LIMPAR LOG", self._limpar_log, w=110).pack(side="right")

    def _montar_acoes(self):
        self._section(self.tab_acoes, "AÇÕES RÁPIDAS")
        linha = tk.Frame(self.tab_acoes, bg=COR_BG)
        linha.pack(fill="x", padx=12, pady=8)
        tk.Entry(
            linha, textvariable=self._acao_texto,
            bg="#111111", fg=COR_TEXTO, insertbackground=COR_ACENTO,
            relief="flat", font=FONTE_MONO,
        ).pack(side="left", fill="x", expand=True, ipady=7)
        self._btn(linha, "EXECUTAR", self._executar_acao_texto, w=110, primario=True).pack(side="right", padx=(8, 0))

        grid = tk.Frame(self.tab_acoes, bg=COR_BG)
        grid.pack(fill="x", padx=12, pady=8)
        botoes = [
            ("Pesquisa inteligente", "pesquisa {texto} e resume"),
            ("Abrir primeiro resultado", "pesquisa {texto} e abre primeiro resultado"),
            ("Localizar arquivo", "localizar arquivo {texto}"),
            ("Resumir arquivo", "resumir arquivo {texto}"),
            ("Criar lembrete", "me lembra em 10 minutos de {texto}"),
            ("Adicionar memória", "memorize {texto}"),
        ]
        for i, (label, template) in enumerate(botoes):
            self._btn(
                grid,
                label,
                lambda tpl=template: self._executar_template(tpl),
                w=180,
            ).grid(row=i // 3, column=i % 3, sticky="ew", padx=4, pady=4)
        for col in range(3):
            grid.columnconfigure(col, weight=1)

        self._section(self.tab_acoes, "NOTAS")
        notas = tk.Frame(self.tab_acoes, bg=COR_BG)
        notas.pack(fill="x", padx=12, pady=8)
        tk.Label(notas, text="Título:", bg=COR_BG, fg=COR_MUTED, font=FONTE_SMALL).pack(side="left")
        tk.Entry(
            notas, textvariable=self._nota_titulo,
            bg="#111111", fg=COR_TEXTO, relief="flat", font=FONTE_SMALL,
        ).pack(side="left", fill="x", expand=True, padx=8, ipady=5)
        self._btn(notas, "CRIAR NOTA", self._criar_nota_ui, w=120).pack(side="left")
        self._btn(notas, "LISTAR NOTAS", lambda: self._executar_comando("listar notas"), w=130).pack(side="left", padx=8)
        self._btn(notas, "EXPORTAR HIST.", lambda: self._executar_comando("exportar histórico"), w=140).pack(side="left")

    def _montar_memoria(self):
        self._section(self.tab_memoria, "MEMÓRIA EDITÁVEL")
        self.txt_memoria = tk.Text(
            self.tab_memoria, bg=COR_PAINEL, fg=COR_TEXTO,
            font=FONTE_MONO, relief="flat", wrap="word", padx=10, pady=10,
        )
        self.txt_memoria.pack(fill="both", expand=True, padx=12, pady=8)
        bar = tk.Frame(self.tab_memoria, bg=COR_BG)
        bar.pack(fill="x", padx=12, pady=(0, 12))
        self._btn(bar, "ATUALIZAR", self._carregar_memoria_ui, w=110).pack(side="left")
        self._btn(bar, "SALVAR", self._salvar_memoria_ui, w=100, primario=True).pack(side="left", padx=8)
        self._btn(bar, "APAGAR", self._apagar_memoria, w=100).pack(side="right")

    def _montar_config(self):
        self._section(self.tab_config, "CONFIGURAÇÕES")
        form = tk.Frame(self.tab_config, bg=COR_BG)
        form.pack(fill="x", padx=12, pady=8)
        form.columnconfigure(1, weight=1)

        self._label(form, "Groq API Key:", 0)
        tk.Entry(
            form, textvariable=self._api_key, show="•",
            bg="#111111", fg=COR_TEXTO, relief="flat", font=FONTE_SMALL,
            insertbackground=COR_ACENTO,
        ).grid(row=0, column=1, sticky="ew", padx=8, pady=5, ipady=5)
        tk.Checkbutton(
            form, text="Salvar key no cofre", variable=self._lembrar_key,
            state="normal" if KEYRING_AVAILABLE else "disabled",
            bg=COR_BG, fg=COR_MUTED, selectcolor=COR_PAINEL,
        ).grid(row=0, column=2, sticky="w")

        self._label(form, "Microfone:", 1)
        self._microfones_disponiveis = self._listar_microfones_ui()
        tk.OptionMenu(form, self._microfone, *self._microfones_disponiveis).grid(row=1, column=1, sticky="ew", padx=8, pady=5)

        self._label(form, "Voz Edge TTS:", 2)
        tk.Entry(
            form, textvariable=self._voz,
            bg="#111111", fg=COR_TEXTO, relief="flat", font=FONTE_SMALL,
        ).grid(row=2, column=1, sticky="ew", padx=8, pady=5, ipady=5)

        self._label(form, "Modo:", 3)
        modos = ["normal", "curto", "detalhado", "professor", "tecnico", "casual", "programacao", "produtividade", "estudo", "leitura", "reuniao", "aula"]
        tk.OptionMenu(form, self._modo_resposta, *modos).grid(row=3, column=1, sticky="ew", padx=8, pady=5)

        self._label(form, "Velocidade:", 4)
        tk.Scale(form, from_=-30, to=30, orient="horizontal", variable=self._velocidade, bg=COR_BG, fg=COR_MUTED).grid(row=4, column=1, sticky="ew", padx=8)
        self._label(form, "Volume:", 5)
        tk.Scale(form, from_=-50, to=0, orient="horizontal", variable=self._volume, bg=COR_BG, fg=COR_MUTED).grid(row=5, column=1, sticky="ew", padx=8)

        tk.Checkbutton(
            form, text="Sempre ativo, sem palavra Jarvis",
            variable=self._sempre_ativo, bg=COR_BG, fg=COR_MUTED,
            selectcolor=COR_PAINEL,
        ).grid(row=6, column=1, sticky="w", padx=8, pady=8)

        bar = tk.Frame(self.tab_config, bg=COR_BG)
        bar.pack(fill="x", padx=12, pady=8)
        self._btn(bar, "SALVAR CONFIG.", self._salvar_config, w=140, primario=True).pack(side="left")
        self._btn(bar, "CALIBRAR MIC.", self._calibrar_microfone, w=140).pack(side="left", padx=8)
        self._btn(bar, "TESTAR VOZ", lambda: self._garantir_assistente().falar("Teste de voz do Jarvis."), w=120).pack(side="left")

    def _montar_comandos(self):
        self._section(self.tab_comandos, "COMANDOS DISPONÍVEIS")
        self.txt_comandos = tk.Text(
            self.tab_comandos, bg=COR_PAINEL, fg=COR_TEXTO,
            font=FONTE_MONO, relief="flat", wrap="word", padx=12, pady=10,
        )
        self.txt_comandos.pack(fill="both", expand=True, padx=12, pady=8)
        self.txt_comandos.insert("1.0", self._texto_comandos())
        self.txt_comandos.configure(state="disabled")

    def _montar_seguranca(self):
        self._section(self.tab_seg, "SEGURANÇA, PERMISSÕES E AUDITORIA")
        info = (
            "Permissões: segura executa direto; média executa e audita; "
            "alta/crítica exigem 'confirmar ação'. "
            "A IA só pode executar ferramentas registradas, nunca comando livre."
        )
        tk.Label(
            self.tab_seg, text=info, bg=COR_BG, fg=COR_MUTED,
            font=FONTE_SMALL, wraplength=1000, justify="left",
        ).pack(fill="x", padx=12, pady=8)
        bar = tk.Frame(self.tab_seg, bg=COR_BG)
        bar.pack(fill="x", padx=12, pady=4)
        self._btn(bar, "CONFIRMAR AÇÃO", lambda: self._executar_comando("confirmar ação"), w=150, primario=True).pack(side="left")
        self._btn(bar, "CANCELAR AÇÃO", lambda: self._executar_comando("cancelar ação"), w=140).pack(side="left", padx=8)
        self._btn(bar, "ATUALIZAR AUDITORIA", self._carregar_auditoria, w=170).pack(side="right")
        self.txt_audit = tk.Text(
            self.tab_seg, bg=COR_PAINEL, fg=COR_TEXTO,
            font=FONTE_MONO, relief="flat", wrap="word", padx=10, pady=10,
        )
        self.txt_audit.pack(fill="both", expand=True, padx=12, pady=8)
        self._carregar_auditoria()

    # ── Config ────────────────────────────────────────────────

    def _carregar_config(self):
        try:
            cfg = carregar_config()
            self._sempre_ativo.set(bool(cfg.get("sempre_ativo", False)))
            self._voz.set(cfg.get("tts_voice", EDGE_VOICE))
            self._modo_resposta.set(cfg.get("estilo_resposta", ESTILO_RESPOSTA))
            self._velocidade.set(int(cfg.get("tts_rate_percent", self._parse_percent(TTS_RATE))))
            self._volume.set(int(cfg.get("tts_volume_percent", self._parse_percent(TTS_VOLUME))))
            mic_index = cfg.get("microfone_index")
            if mic_index is not None:
                self._microfone.set(str(mic_index))

            api_key, origem = carregar_api_key()
            self._api_key.set(api_key)
            self._lembrar_key.set(origem == "keyring")
            if origem == "env":
                self._log(f"✓ API Key Groq carregada de {ENV_GROQ_API_KEY}.", "sucesso")
            elif origem == "keyring":
                self._log("✓ API Key Groq carregada do cofre do sistema.", "sucesso")
        except Exception as exc:
            self._log(f"Erro ao carregar config: {exc}", "erro")

    def _salvar_config(self):
        try:
            salvar_config({
                "sempre_ativo": self._sempre_ativo.get(),
                "microfone_index": self._obter_microfone_index(),
                "tts_voice": self._voz.get().strip() or EDGE_VOICE,
                "tts_rate_percent": self._velocidade.get(),
                "tts_volume_percent": self._volume.get(),
                "estilo_resposta": self._modo_resposta.get(),
            })
            if self._lembrar_key.get():
                erro = salvar_api_key(self._api_key.get())
                if erro:
                    self._log(erro, "erro")
            self._log("Configurações salvas.", "sucesso")
        except Exception as exc:
            self._log(f"Erro ao salvar configuração: {exc}", "erro")

    def _criar_assistente(self, modo_sempre_ativo: Optional[bool] = None) -> Assistente:
        if modo_sempre_ativo is None:
            modo_sempre_ativo = self._sempre_ativo.get()
        return Assistente(
            api_key=self._api_key.get().strip(),
            log_cb=self._log,
            status_cb=self._set_status,
            modo_sempre_ativo=modo_sempre_ativo,
            microfone_index=self._obter_microfone_index(),
            tts_voice=self._voz.get().strip() or EDGE_VOICE,
            tts_rate=self._format_percent(self._velocidade.get()),
            tts_volume=self._format_percent(self._volume.get()),
            estilo_resposta=self._modo_resposta.get(),
        )

    def _garantir_assistente(self) -> Assistente:
        if not self.assistente:
            self.assistente = self._criar_assistente(modo_sempre_ativo=True)
        else:
            self.assistente.microfone_index = self._obter_microfone_index()
            self.assistente.tts_voice = self._voz.get().strip() or EDGE_VOICE
            self.assistente.tts_rate = self._format_percent(self._velocidade.get())
            self.assistente.tts_volume = self._format_percent(self._volume.get())
            self.assistente.estilo_resposta = self._modo_resposta.get()
        return self.assistente

    # ── Ações UI ──────────────────────────────────────────────

    def _toggle_escuta(self):
        if not self._escutando:
            self._iniciar_escuta()
        else:
            self._parar_escuta()

    def _iniciar_escuta(self):
        self._salvar_config()
        self.assistente = self._criar_assistente()
        self._escutando = True
        self.btn_mic.configure(text="⏹ PARAR ESCUTA", bg=COR_ERRO, fg="white")
        self._set_status("🟢 ONLINE")
        if SR_AVAILABLE:
            self._log("Escuta ativada.", "sucesso")
            self.assistente.iniciar_escuta()
        else:
            self._log("Modo texto ativo.", "sistema")

    def _parar_escuta(self):
        if self.assistente:
            self.assistente.parar_escuta()
        self._escutando = False
        self.btn_mic.configure(text="▶ INICIAR ESCUTA", bg=COR_ACENTO, fg=COR_BG)
        self._set_status("⏹️ OFFLINE")
        self._log("Escuta desativada.", "sistema")

    def _enviar_texto(self, event=None):
        texto = self.entry_cmd.get().strip()
        if not texto:
            return
        self.entry_cmd.delete(0, "end")
        self._executar_comando(texto)

    def _executar_comando(self, texto: str):
        self._salvar_config()
        assistente = self._garantir_assistente()
        threading.Thread(target=assistente.processar, args=(texto,), daemon=True).start()

    def _executar_acao_texto(self):
        texto = self._acao_texto.get().strip()
        if texto:
            self._executar_comando(texto)

    def _executar_template(self, template: str):
        texto = self._acao_texto.get().strip()
        if not texto:
            self._log("Preencha o campo de ação primeiro.", "erro")
            return
        self._executar_comando(template.format(texto=texto))

    def _criar_nota_ui(self):
        titulo = self._nota_titulo.get().strip() or "nota"
        conteudo = self._acao_texto.get().strip()
        self._executar_comando(f"criar nota {titulo}: {conteudo}")

    def _calibrar_microfone(self):
        self._salvar_config()
        assistente = self._garantir_assistente()
        threading.Thread(
            target=lambda: self._log(assistente.calibrar_microfone(), "sucesso"),
            daemon=True,
        ).start()

    def _parar_fala(self):
        if self.assistente:
            self._log(self.assistente.parar_fala(), "sistema")

    def _analisar_tela_btn(self):
        if not self._api_key.get().strip():
            self._log("⚠ Cole sua API Key do Groq primeiro.", "erro")
            return
        assistente = self._garantir_assistente()
        threading.Thread(target=assistente.analisar_tela_e_falar, args=("analisa minha tela",), daemon=True).start()

    def _ler_pagina_btn(self):
        self._executar_comando("Jarvis, ler página atual")

    def _resumir_pagina_btn(self):
        self._executar_comando("Jarvis, resumir página atual")

    def _carregar_memoria_ui(self):
        assistente = self._garantir_assistente()
        self.txt_memoria.delete("1.0", "end")
        self.txt_memoria.insert("1.0", "\n".join(assistente.fatos))

    def _salvar_memoria_ui(self):
        assistente = self._garantir_assistente()
        linhas = self.txt_memoria.get("1.0", "end").splitlines()
        assistente.memoria.substituir_por_linhas(linhas)
        self._log("Memória salva.", "sucesso")

    def _apagar_memoria(self):
        if messagebox.askyesno("Apagar Memória", "Apagar toda a memória do Jarvis?"):
            if self.assistente:
                self.assistente.limpar_memoria()
            else:
                Path(MEMORIA_FILE).unlink(missing_ok=True)
            self.txt_memoria.delete("1.0", "end")
            self._log("Memória apagada.", "sucesso")

    def _carregar_auditoria(self):
        if not hasattr(self, "txt_audit"):
            return
        self.txt_audit.delete("1.0", "end")
        path = Path(AUDIT_FILE)
        if not path.exists():
            self.txt_audit.insert("1.0", "Sem auditoria registrada ainda.")
            return
        linhas = path.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
        self.txt_audit.insert("1.0", "\n".join(linhas))

    def _limpar_log(self):
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    # ── Helpers ───────────────────────────────────────────────

    def _parse_percent(self, valor: str) -> int:
        try:
            return int(str(valor).replace("%", ""))
        except ValueError:
            return 0

    def _format_percent(self, valor: int) -> str:
        valor = max(-50, min(50, int(valor)))
        return f"{valor:+d}%"

    def _obter_microfone_index(self) -> Optional[int]:
        valor = self._microfone.get()
        if not valor or valor == "Padrão":
            return None
        try:
            return int(valor.split(":", 1)[0])
        except ValueError:
            return None

    def _listar_microfones_ui(self) -> list[str]:
        nomes = Assistente.listar_microfones()
        return ["Padrão"] + [f"{i}: {nome[:55]}" for i, nome in enumerate(nomes)] if nomes else ["Padrão"]

    def _log(self, msg: str, tipo: str = "sistema"):
        def _do():
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            prefixos = {
                "usuario": f"[{ts}] VOCÊ   › ",
                "assistente": f"[{ts}] IA     › ",
                "sistema": f"[{ts}] SYS    › ",
                "erro": f"[{ts}] ERRO   › ",
                "sucesso": f"[{ts}] OK     › ",
            }
            linha = prefixos.get(tipo, f"[{ts}] ") + msg + "\n"
            self.txt_log.configure(state="normal")
            self.txt_log.insert("end", linha, tipo)
            self.txt_log.configure(state="disabled")
            self.txt_log.see("end")
        self.root.after(0, _do)

    def _set_status(self, txt: str):
        mapa = {
            "🟢": COR_SUCESSO,
            "🎙️": COR_ACENTO,
            "⚙️": "#ffcc00",
            "🔊": COR_ASSIST,
            "⏹️": COR_MUTED,
            "●": COR_MUTED,
        }
        cor = COR_MUTED
        for emoji, c in mapa.items():
            if emoji in txt:
                cor = c
                break
        self.root.after(0, lambda: self.lbl_status.configure(text=txt, fg=cor))

    def _btn(self, parent, texto, cmd, w=None, primario=False):
        b = tk.Button(
            parent, text=texto, command=cmd,
            bg=COR_ACENTO if primario else "#1c1c1c",
            fg=COR_BG if primario else COR_MUTED,
            activebackground=COR_ACENTO2 if primario else "#2a2a2a",
            activeforeground=COR_BG if primario else COR_TEXTO,
            relief="flat", bd=0, font=FONTE_BTN, cursor="hand2", pady=7,
        )
        if w:
            b.configure(width=max(8, int(w / 10)))
        return b

    def _section(self, parent, text):
        tk.Label(
            parent, text=text, bg=COR_BG, fg=COR_ACENTO,
            font=FONTE_SMALL, anchor="w",
        ).pack(fill="x", padx=12, pady=(12, 4))

    def _label(self, parent, text, row):
        tk.Label(parent, text=text, bg=COR_BG, fg=COR_MUTED, font=FONTE_SMALL).grid(row=row, column=0, sticky="w", pady=5)

    def _texto_comandos(self) -> str:
        return """
Navegador e pesquisa
- Jarvis, pesquisa X e resume
- Jarvis, pesquisa X e abre primeiro resultado
- Jarvis, ler página atual
- Jarvis, resumir página atual
- Jarvis, abrir YouTube
- Jarvis, fechar aba

Ferramentas e arquivos
- Jarvis, localizar arquivo contrato
- Jarvis, resumir arquivo caminho/ou/nome
- Jarvis, abrir arquivo caminho
- Jarvis, renomear arquivo
- Jarvis, criar nota titulo: conteúdo
- Jarvis, listar notas

Voz e modos
- Jarvis, calibrar microfone
- Jarvis, parar de falar
- Jarvis, modo professor
- Jarvis, modo programação
- Jarvis, modo reunião
- Jarvis, modo aula

Segurança
- Jarvis, confirmar ação
- Jarvis, cancelar ação
- Jarvis, bloquear tela
- Jarvis, desligar computador

Memória e produtividade
- Jarvis, memorize que eu gosto de Python
- Jarvis, o que você sabe sobre mim?
- Jarvis, me lembra em 10 minutos de beber água
- Jarvis, exportar histórico
        """.strip()

    def _fechar(self):
        if self.assistente:
            self.assistente.encerrar()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
