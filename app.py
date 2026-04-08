"""
Interface gráfica do Jarvis.
Constrói e gerencia a janela principal com tkinter.
"""

import datetime
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from assistant import Assistente
from config import (
    CONFIG_FILE, COR_ACENTO, COR_ACENTO2, COR_ASSIST, COR_BG,
    COR_BORDA, COR_ERRO, COR_MUTED, COR_PAINEL, COR_SUCESSO,
    COR_TEXTO, COR_USUARIO, FONTE_BTN, FONTE_MONO, FONTE_SMALL,
    FONTE_STATUS, FONTE_TITULO,
)
from dependencies import (
    CTK_AVAILABLE, EDGE_TTS_AVAILABLE, GROQ_AVAILABLE,
    PILLOW_AVAILABLE, SR_AVAILABLE, ctk,
)


class App:
    """Janela principal do Assistente de Voz IA (Jarvis)."""

    def __init__(self):
        self._criar_janela()

        self.assistente: Assistente = None  # type: ignore
        self._api_key      = tk.StringVar()
        self._sempre_ativo = tk.BooleanVar(value=False)
        self._escutando    = False

        self._construir_ui()
        self._carregar_config()

    # ── Janela ─────────────────────────────────────────────────

    def _criar_janela(self):
        if CTK_AVAILABLE:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("dark-blue")
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()

        self.root.title("Assistente de Voz IA — Jarvis")
        self.root.geometry("780x680")
        self.root.configure(bg=COR_BG)
        self.root.resizable(True, True)
        self.root.minsize(600, 500)

    # ── Configurações salvas ────────────────────────────────────

    def _carregar_config(self):
        try:
            cfg_path = Path(CONFIG_FILE)
            if cfg_path.exists():
                with open(cfg_path, "r") as f:
                    cfg = json.load(f)
                self._api_key.set(cfg.get("groq_api_key", ""))
                self._sempre_ativo.set(cfg.get("sempre_ativo", False))
                if cfg.get("groq_api_key"):
                    self._log("✓ API Key Groq carregada.", "sucesso")
        except Exception as exc:
            self._log(f"Erro ao carregar config: {exc}", "erro")

    def _salvar_config(self):
        try:
            cfg = {
                "groq_api_key": self._api_key.get().strip(),
                "sempre_ativo": self._sempre_ativo.get(),
            }
            with open(CONFIG_FILE, "w") as f:
                json.dump(cfg, f)
        except Exception:
            pass

    # ── Construção da UI ───────────────────────────────────────

    def _construir_ui(self):
        root = self.root

        # ── Header ────────────────────────────────────────────
        header = tk.Frame(root, bg=COR_BG)
        header.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(
            header, text="◈ ASSISTENTE VOZ IA",
            font=FONTE_TITULO, bg=COR_BG, fg=COR_ACENTO,
        ).pack(side="left")

        self.lbl_status = tk.Label(
            header, text="● OFFLINE",
            font=FONTE_STATUS, bg=COR_BG, fg=COR_MUTED,
        )
        self.lbl_status.pack(side="right", padx=4)

        # Linhas decorativas
        tk.Frame(root, bg=COR_ACENTO, height=1).pack(fill="x", padx=20, pady=(8, 0))
        tk.Frame(root, bg=COR_BORDA,  height=1).pack(fill="x", padx=20, pady=(1, 12))

        # ── Config strip (API Key) ─────────────────────────────
        cfg_frame = tk.Frame(root, bg=COR_PAINEL, pady=8, padx=14)
        cfg_frame.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(
            cfg_frame, text="GROQ API KEY:",
            font=FONTE_SMALL, bg=COR_PAINEL, fg=COR_MUTED,
        ).grid(row=0, column=0, sticky="w")

        self.entry_key = tk.Entry(
            cfg_frame, textvariable=self._api_key,
            show="•", width=38,
            bg="#1a1a1a", fg=COR_TEXTO,
            insertbackground=COR_ACENTO,
            relief="flat", font=FONTE_SMALL, bd=0,
        )
        self.entry_key.grid(row=0, column=1, padx=(6, 16), sticky="ew")

        tk.Checkbutton(
            cfg_frame, text="Sempre ativo (sem 'Jarvis')",
            variable=self._sempre_ativo,
            bg=COR_PAINEL, fg=COR_MUTED,
            selectcolor=COR_BG,
            activebackground=COR_PAINEL,
            activeforeground=COR_ACENTO,
            font=FONTE_SMALL,
        ).grid(row=0, column=2, sticky="w")

        cfg_frame.columnconfigure(1, weight=1)

        # ── Terminal de log ────────────────────────────────────
        log_frame = tk.Frame(root, bg=COR_PAINEL, bd=0)
        log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        tk.Frame(log_frame, bg=COR_BORDA, height=1).pack(fill="x")
        tk.Label(
            log_frame, text="  TERMINAL DE COMANDO",
            font=FONTE_SMALL, bg=COR_PAINEL, fg=COR_MUTED, anchor="w",
        ).pack(fill="x")
        tk.Frame(log_frame, bg=COR_BORDA, height=1).pack(fill="x")

        self.txt_log = tk.Text(
            log_frame,
            bg=COR_PAINEL, fg=COR_TEXTO,
            font=FONTE_MONO, relief="flat", bd=0,
            wrap="word", state="disabled", cursor="arrow",
            selectbackground=COR_ACENTO, selectforeground=COR_BG,
            padx=12, pady=8,
        )
        self.txt_log.pack(fill="both", expand=True, side="left")

        sb = tk.Scrollbar(
            log_frame, command=self.txt_log.yview,
            bg=COR_BORDA, troughcolor=COR_BG,
            activebackground=COR_ACENTO, relief="flat",
        )
        sb.pack(side="right", fill="y")
        self.txt_log.configure(yscrollcommand=sb.set)

        # Tags de cor por tipo de mensagem
        self.txt_log.tag_config("usuario",    foreground=COR_USUARIO)
        self.txt_log.tag_config("assistente", foreground=COR_ASSIST)
        self.txt_log.tag_config("sistema",    foreground=COR_MUTED)
        self.txt_log.tag_config("erro",       foreground=COR_ERRO)
        self.txt_log.tag_config("sucesso",    foreground=COR_SUCESSO)

        # ── Input de texto ─────────────────────────────────────
        inp_frame = tk.Frame(root, bg=COR_BG)
        inp_frame.pack(fill="x", padx=20, pady=(0, 8))

        tk.Label(
            inp_frame, text="›",
            font=("Courier New", 16, "bold"),
            bg=COR_BG, fg=COR_ACENTO,
        ).pack(side="left")

        self.entry_cmd = tk.Entry(
            inp_frame,
            bg="#111111", fg=COR_TEXTO,
            insertbackground=COR_ACENTO,
            relief="flat", font=FONTE_MONO, bd=0,
        )
        self.entry_cmd.pack(side="left", fill="x", expand=True, ipady=6, padx=4)
        self.entry_cmd.bind("<Return>", self._enviar_texto)

        self._btn(inp_frame, "ENVIAR", self._enviar_texto, w=80).pack(
            side="right", padx=(6, 0)
        )

        # ── Botões de ação ─────────────────────────────────────
        btn_frame = tk.Frame(root, bg=COR_BG)
        btn_frame.pack(fill="x", padx=20, pady=(0, 16))

        self.btn_mic = self._btn(
            btn_frame, "▶  INICIAR ESCUTA",
            self._toggle_escuta, w=200, primario=True,
        )
        self.btn_mic.pack(side="left")

        self._btn(btn_frame, "🗑  LIMPAR LOG",    self._limpar_log,       w=140).pack(side="left", padx=(8, 0))
        self._btn(btn_frame, "📸  ANALISAR TELA", self._analisar_tela_btn, w=160).pack(side="left", padx=(8, 0))
        self._btn(btn_frame, "🧠  MEMÓRIA",       self._ver_memoria,      w=120).pack(side="left", padx=(8, 0))
        self._btn(btn_frame, "🗑  APAGAR MEM.",   self._apagar_memoria,   w=140).pack(side="left", padx=(8, 0))
        self._btn(btn_frame, "?  COMANDOS",       self._mostrar_ajuda,    w=140).pack(side="right")

        # Borda inferior
        tk.Frame(root, bg=COR_ACENTO, height=1).pack(fill="x", side="bottom")

        # Mensagens iniciais
        self._log("Sistema iniciado. Clique em INICIAR ESCUTA para começar.", "sistema")
        self._log("Diga 'Jarvis, [comando]' ou use o campo de texto abaixo.", "sistema")
        self._log("API Groq gratuita em: console.groq.com", "sistema")

        if not SR_AVAILABLE:
            self._log("⚠ speech_recognition não instalado — só modo texto.", "erro")
        if not EDGE_TTS_AVAILABLE:
            self._log("⚠ edge-tts não instalado — rode: pip install edge-tts pygame", "erro")
        if not GROQ_AVAILABLE:
            self._log("⚠ groq não instalado — rode: pip install groq", "erro")
        if not PILLOW_AVAILABLE:
            self._log("⚠ pillow não instalado — rode: pip install pillow", "erro")

    # ── Fábrica de botões ──────────────────────────────────────

    def _btn(self, parent, texto, cmd, w=None, primario=False):
        cor_bg  = COR_ACENTO  if primario else "#1c1c1c"
        cor_fg  = COR_BG      if primario else COR_MUTED
        cor_act = COR_ACENTO2 if primario else "#2a2a2a"
        b = tk.Button(
            parent, text=texto, command=cmd,
            bg=cor_bg, fg=cor_fg,
            activebackground=cor_act, activeforeground=cor_fg,
            relief="flat", bd=0,
            font=FONTE_BTN,
            cursor="hand2",
            pady=7,
        )
        return b

    # ── Log ────────────────────────────────────────────────────

    def _log(self, msg: str, tipo: str = "sistema"):
        def _do():
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            prefixos = {
                "usuario":    f"[{ts}] VOCÊ   › ",
                "assistente": f"[{ts}] IA     › ",
                "sistema":    f"[{ts}] SYS    › ",
                "erro":       f"[{ts}] ERRO   › ",
                "sucesso":    f"[{ts}] OK     › ",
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
            "⏹️": COR_MUTED,
            "●":  COR_MUTED,
        }
        cor = COR_MUTED
        for emoji, c in mapa.items():
            if emoji in txt:
                cor = c
                break
        self.root.after(0, lambda: self.lbl_status.configure(text=txt, fg=cor))

    # ── Ações dos botões ───────────────────────────────────────

    def _toggle_escuta(self):
        if not self._escutando:
            self._iniciar_escuta()
        else:
            self._parar_escuta()

    def _iniciar_escuta(self):
        self._salvar_config()
        self.assistente = Assistente(
            api_key=self._api_key.get().strip(),
            log_cb=self._log,
            status_cb=self._set_status,
            modo_sempre_ativo=self._sempre_ativo.get(),
        )
        self._escutando = True
        self.btn_mic.configure(text="⏹  PARAR ESCUTA", bg=COR_ERRO, fg="white")
        self._set_status("🟢 ONLINE")

        if SR_AVAILABLE:
            self._log("Escuta ativada! Diga 'Jarvis' + comando.", "sucesso")
            self.assistente.iniciar_escuta()
        else:
            self._log("Modo texto ativo (speech_recognition não instalado).", "sistema")

    def _parar_escuta(self):
        if self.assistente:
            self.assistente.parar_escuta()
        self._escutando = False
        self.btn_mic.configure(text="▶  INICIAR ESCUTA", bg=COR_ACENTO, fg=COR_BG)
        self._set_status("⏹️ OFFLINE")
        self._log("Escuta desativada.", "sistema")

    def _enviar_texto(self, event=None):
        texto = self.entry_cmd.get().strip()
        if not texto:
            return
        self.entry_cmd.delete(0, "end")
        self._salvar_config()

        if not self.assistente:
            self.assistente = Assistente(
                api_key=self._api_key.get().strip(),
                log_cb=self._log,
                status_cb=self._set_status,
                modo_sempre_ativo=True,
            )

        threading.Thread(
            target=self.assistente.processar,
            args=(texto,),
            daemon=True,
        ).start()

    def _analisar_tela_btn(self):
        """Dispara análise de tela diretamente pelo botão."""
        if not self.assistente:
            self.assistente = Assistente(
                api_key=self._api_key.get().strip(),
                log_cb=self._log,
                status_cb=self._set_status,
                modo_sempre_ativo=True,
            )
        if not self._api_key.get().strip():
            self._log("⚠ Cole sua API Key do Groq no campo acima primeiro!", "erro")
            return
        self._salvar_config()
        self._log("📸 Analisando tela...", "sistema")
        threading.Thread(
            target=self.assistente._analisar_e_falar,
            args=("analisa minha tela",),
            daemon=True,
        ).start()

    def _ver_memoria(self):
        if self.assistente and self.assistente.fatos:
            fatos = "\n".join(f"• {f}" for f in self.assistente.fatos)
            messagebox.showinfo(
                "🧠 Memória do Jarvis", f"Fatos aprendidos:\n\n{fatos}"
            )
        else:
            messagebox.showinfo(
                "🧠 Memória do Jarvis",
                "Nenhum fato memorizado ainda.\n"
                "Converse com o Jarvis e ele aprenderá sobre você!",
            )

    def _apagar_memoria(self):
        if messagebox.askyesno(
            "Apagar Memória", "Tem certeza que deseja apagar toda a memória do Jarvis?"
        ):
            if self.assistente:
                self.assistente.limpar_memoria()
            else:
                from config import MEMORIA_FILE
                Path(MEMORIA_FILE).unlink(missing_ok=True)
            self._log("🧹 Memória apagada com sucesso!", "sucesso")

    def _limpar_log(self):
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    def _mostrar_ajuda(self):
        ajuda = """
╔══════════════════════════════════════╗
║         COMANDOS DISPONÍVEIS         ║
╠══════════════════════════════════════╣
║  NAVEGADOR (Chrome)                  ║
║  · Jarvis, pesquisar no YouTube X   ║
║  · Jarvis, pesquisar no Google X    ║
║  · Jarvis, fechar aba               ║
║  · Jarvis, nova aba                 ║
║  · Jarvis, próxima aba              ║
║  · Jarvis, voltar página            ║
║  · Jarvis, recarregar               ║
║  · Jarvis, rolar pra baixo          ║
║  · Jarvis, rolar pra cima           ║
║  · Jarvis, ir pro topo              ║
║  · Jarvis, fechar navegador         ║
╠══════════════════════════════════════╣
║  SITES                               ║
║  · Jarvis, abrir YouTube            ║
║  · Jarvis, abrir WhatsApp           ║
║  · Jarvis, abrir Netflix            ║
╠══════════════════════════════════════╣
║  APLICATIVOS                         ║
║  · Jarvis, abrir Spotify            ║
║  · Jarvis, abrir Discord            ║
║  · Jarvis, abrir Valorant           ║
╠══════════════════════════════════════╣
║  SISTEMA                             ║
║  · Jarvis, que horas são?           ║
║  · Jarvis, bloquear tela            ║
║  · Jarvis, analisa minha tela       ║
╚══════════════════════════════════════╝
        """.strip()
        messagebox.showinfo("Comandos Disponíveis", ajuda)

    # ── Run ────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()
