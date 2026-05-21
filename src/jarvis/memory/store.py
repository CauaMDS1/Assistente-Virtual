"""
Gerenciador de memória persistente do Jarvis.
Salva e carrega fatos sobre o usuário em disco.
"""

import json
from pathlib import Path
import re
import time
from typing import Any, Callable, Dict, List, Optional

from jarvis.config.settings import GATILHOS_MEMORIZAR, MAX_FATOS, MEMORIA_FILE


class GerenciadorMemoria:
    """Cuida da memória de longo prazo do Jarvis."""

    def __init__(self, log_cb: Optional[Callable] = None):
        self.log   = log_cb or print
        self.fatos: List[Dict[str, str]] = []
        self._carregar()

    # ── Persistência ──────────────────────────────────────────

    def _carregar(self):
        """Carrega fatos de sessões anteriores."""
        try:
            caminho = Path(MEMORIA_FILE)
            if caminho.exists():
                with open(caminho, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                fatos = []
                for fato in dados.get("fatos", []):
                    fato_normalizado = self._normalizar_fato(fato)
                    if fato_normalizado:
                        fatos.append(fato_normalizado)
                self.fatos = self._ativos(fatos)
                if self.fatos:
                    self.log(
                        f"🧠 Memória carregada: {len(self.fatos)} fato(s) lembrado(s).",
                        "sucesso",
                    )
        except Exception as exc:
            self.log(f"Erro ao carregar memória: {exc}", "erro")
            self.fatos = []

    def salvar(self):
        """Persiste os fatos em disco."""
        try:
            self.fatos = self._ativos(self.fatos)
            with open(MEMORIA_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {"fatos": self.fatos[-MAX_FATOS:]},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception as exc:
            self.log(f"Erro ao salvar memória: {exc}", "erro")

    def limpar(self):
        """Remove todos os fatos da memória e do disco."""
        self.fatos = []
        try:
            Path(MEMORIA_FILE).unlink(missing_ok=True)
        except Exception as exc:
            self.log(f"Erro ao apagar memória: {exc}", "erro")
        self.log("🧹 Memória apagada!", "sistema")

    # ── Extração automática ────────────────────────────────────

    def tentar_extrair(self, texto_usuario: str):
        """
        Analisa a fala do usuário e guarda informações pessoais
        que contenham gatilhos pré-definidos.
        """
        u = texto_usuario.lower()
        if any(p in u for p in ["não memorize", "não memoriza", "não salva isso"]):
            return

        fato = self._extrair_fato(texto_usuario)
        if not fato and any(gatilho in u for gatilho in GATILHOS_MEMORIZAR):
            fato = {"tipo": "observação", "valor": texto_usuario.strip()}

        if fato and not self._existe_fato(fato):
            self.fatos.append(fato)
            self.salvar()
            self.log(f"🧠 Memorizado: {self._formatar_fato(fato)[:90]}", "sistema")

    def _extrair_fato(self, texto_usuario: str) -> Optional[Dict[str, str]]:
        texto = texto_usuario.strip()

        padroes = [
            ("nome", r"(?:me chamo|meu nome é|pode me chamar(?: de)?)\s+(.+)"),
            ("gosta", r"(?:eu gosto de|eu adoro|curto muito)\s+(.+)"),
            ("prefere", r"(?:eu prefiro|prefiro)\s+(.+)"),
            ("não gosta", r"(?:não gosto de|eu odeio|detesto)\s+(.+)"),
            ("cidade", r"(?:eu moro em|minha cidade é|moro em)\s+(.+)"),
            ("trabalho", r"(?:eu trabalho como|eu trabalho com|minha profissão é)\s+(.+)"),
            ("estudo", r"(?:eu estudo|meu curso é|minha faculdade é)\s+(.+)"),
            ("idade", r"(?:tenho|minha idade é)\s+(\d{1,3})(?:\s+anos)?"),
        ]

        for tipo, padrao in padroes:
            match = re.search(padrao, texto, flags=re.IGNORECASE)
            if match:
                valor = self._limpar_valor(match.group(1))
                if valor:
                    return {"tipo": tipo, "valor": valor}

        return None

    def _limpar_valor(self, valor: str) -> str:
        valor = valor.strip(" .,!?:;\"'")
        valor = re.sub(r"\s+", " ", valor)
        return valor[:120]

    def _normalizar_fato(self, fato: Any) -> Optional[Dict[str, str]]:
        if isinstance(fato, dict):
            tipo = str(fato.get("tipo", "observação")).strip()
            valor = str(fato.get("valor", "")).strip()
            expires_at = fato.get("expires_at")
            if valor:
                normalizado = {"tipo": tipo, "valor": valor}
                if expires_at:
                    normalizado["expires_at"] = str(expires_at)
                return normalizado
        if isinstance(fato, str) and fato.strip():
            return {"tipo": "observação", "valor": fato.strip()}
        return None

    def _existe_fato(self, novo_fato: Dict[str, str]) -> bool:
        novo_tipo = novo_fato["tipo"].lower()
        novo_valor = novo_fato["valor"].lower()
        return any(
            fato["tipo"].lower() == novo_tipo and fato["valor"].lower() == novo_valor
            for fato in self.fatos
        )

    def _formatar_fato(self, fato: Dict[str, str]) -> str:
        tipo = fato.get("tipo", "observação")
        valor = fato.get("valor", "")
        return f"{tipo}: {valor}"

    def listar_fatos(self) -> List[str]:
        self.fatos = self._ativos(self.fatos)
        return [self._formatar_fato(fato) for fato in self.fatos]

    def substituir_por_linhas(self, linhas: List[str]):
        novos: List[Dict[str, str]] = []
        for linha in linhas:
            linha = linha.strip()
            if not linha:
                continue
            if ":" in linha:
                tipo, valor = linha.split(":", 1)
                fato = {"tipo": tipo.strip() or "observação", "valor": valor.strip()}
            else:
                fato = {"tipo": "observação", "valor": linha}
            if fato["valor"] and not any(
                f["tipo"].lower() == fato["tipo"].lower()
                and f["valor"].lower() == fato["valor"].lower()
                for f in novos
            ):
                novos.append(fato)
        self.fatos = novos[-MAX_FATOS:]
        self.salvar()

    def adicionar(self, tipo: str, valor: str, ttl_segundos: Optional[int] = None):
        fato = {"tipo": tipo.strip() or "observação", "valor": valor.strip()}
        if ttl_segundos:
            fato["expires_at"] = str(time.time() + ttl_segundos)
        if fato["valor"] and not self._existe_fato(fato):
            self.fatos.append(fato)
            self.salvar()

    def buscar(self, consulta: str, limite: int = 5) -> List[str]:
        consulta_tokens = set(re.findall(r"\w+", consulta.lower()))
        pontuados = []
        for fato in self._ativos(self.fatos):
            texto = self._formatar_fato(fato)
            tokens = set(re.findall(r"\w+", texto.lower()))
            score = len(consulta_tokens & tokens)
            if score:
                pontuados.append((score, texto))
        pontuados.sort(reverse=True)
        return [texto for _, texto in pontuados[:limite]]

    def esquecer(self, consulta: str) -> int:
        consulta = consulta.lower().strip()
        antes = len(self.fatos)
        self.fatos = [
            fato for fato in self.fatos
            if consulta not in self._formatar_fato(fato).lower()
        ]
        removidos = antes - len(self.fatos)
        if removidos:
            self.salvar()
        return removidos

    def _ativos(self, fatos: List[Dict[str, str]]) -> List[Dict[str, str]]:
        agora = time.time()
        ativos = []
        for fato in fatos:
            expires_at = fato.get("expires_at")
            if expires_at:
                try:
                    if float(expires_at) < agora:
                        continue
                except ValueError:
                    pass
            ativos.append(fato)
        return ativos

    # ── Consulta ───────────────────────────────────────────────

    def contexto_para_prompt(self, limite: int = 15) -> str:
        """
        Retorna uma string formatada com os últimos fatos para
        incluir no system prompt do Groq.
        """
        if not self.fatos:
            return ""
        linhas = "\n".join(f"- {f}" for f in self.listar_fatos()[-limite:])
        return f"\n\nCoisas que você já aprendeu sobre o usuário:\n{linhas}"
