"""
Gerenciador de memória persistente do Jarvis.
Salva e carrega fatos sobre o usuário em disco.
"""

import json
from pathlib import Path
from typing import Callable, List, Optional

from config import GATILHOS_MEMORIZAR, MAX_FATOS, MEMORIA_FILE


class GerenciadorMemoria:
    """Cuida da memória de longo prazo do Jarvis."""

    def __init__(self, log_cb: Optional[Callable] = None):
        self.log   = log_cb or print
        self.fatos: List[str] = []
        self._carregar()

    # ── Persistência ──────────────────────────────────────────

    def _carregar(self):
        """Carrega fatos de sessões anteriores."""
        try:
            caminho = Path(MEMORIA_FILE)
            if caminho.exists():
                with open(caminho, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                self.fatos = dados.get("fatos", [])
                if self.fatos:
                    self.log(
                        f"🧠 Memória carregada: {len(self.fatos)} fato(s) lembrado(s).",
                        "sucesso",
                    )
        except Exception:
            self.fatos = []

    def salvar(self):
        """Persiste os fatos em disco."""
        try:
            with open(MEMORIA_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {"fatos": self.fatos[-MAX_FATOS:]},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception:
            pass

    def limpar(self):
        """Remove todos os fatos da memória e do disco."""
        self.fatos = []
        try:
            Path(MEMORIA_FILE).unlink(missing_ok=True)
        except Exception:
            pass
        self.log("🧹 Memória apagada!", "sistema")

    # ── Extração automática ────────────────────────────────────

    def tentar_extrair(self, texto_usuario: str):
        """
        Analisa a fala do usuário e guarda informações pessoais
        que contenham gatilhos pré-definidos.
        """
        u = texto_usuario.lower()
        for gatilho in GATILHOS_MEMORIZAR:
            if gatilho in u:
                fato = f"Usuário disse: '{texto_usuario.strip()}'"
                if fato not in self.fatos:
                    self.fatos.append(fato)
                    self.salvar()
                    self.log(f"🧠 Memorizado: {fato[:70]}", "sistema")
                break

    # ── Consulta ───────────────────────────────────────────────

    def contexto_para_prompt(self, limite: int = 15) -> str:
        """
        Retorna uma string formatada com os últimos fatos para
        incluir no system prompt do Groq.
        """
        if not self.fatos:
            return ""
        linhas = "\n".join(f"- {f}" for f in self.fatos[-limite:])
        return f"\n\nCoisas que você já aprendeu sobre o usuário:\n{linhas}"
