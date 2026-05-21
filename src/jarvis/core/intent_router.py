"""
Roteador leve de intenções para o Jarvis.

Ele não substitui o Groq; apenas decide quando um pedido deve virar ação local,
pesquisa, leitura, modo, rotina ou conversa normal.
"""

from dataclasses import dataclass
import re
from typing import Optional

from jarvis.core.text_utils import normalizar_comando


@dataclass
class Intent:
    nome: str
    argumento: str = ""
    confianca: float = 1.0


class RoteadorIntencao:
    """Classifica comandos naturais em intenções executáveis."""

    def classificar(self, texto: str) -> Intent:
        t = normalizar_comando(texto)

        if any(p in t for p in ["parar de falar", "cala", "silencio", "interromper fala"]):
            return Intent("parar_fala")

        if any(p in t for p in ["calibrar microfone", "calibrar ruido", "calibrar ambiente"]):
            return Intent("calibrar_microfone")

        modo = self._extrair_modo(t)
        if modo:
            return Intent("modo", modo)

        if any(p in t for p in ["modo trabalho", "rotina trabalho", "começar trabalho", "comecar trabalho"]):
            return Intent("rotina", "trabalho")

        if any(p in t for p in ["modo estudo", "rotina estudo", "começar estudo", "comecar estudo"]):
            return Intent("rotina", "estudo")

        if any(p in t for p in ["o que voce fez", "historico de tarefas", "ultimas acoes", "ultima acao"]):
            return Intent("historico_tarefas")

        if any(p in t for p in ["exportar historico", "salvar historico", "guardar conversa"]):
            return Intent("exportar_historico")

        if any(p in t for p in ["repete a ultima", "repetir ultima", "faz de novo"]):
            return Intent("repetir_ultima")

        if any(p in t for p in ["ler pagina", "leia a pagina", "ler site", "leia o site"]):
            return Intent("ler_pagina")

        if any(p in t for p in ["ler selecionado", "ler texto selecionado", "ler clipboard", "ler area de transferencia"]):
            return Intent("ler_clipboard")

        if any(p in t for p in ["resumir pagina", "resuma a pagina", "resume a pagina", "resumir site"]):
            return Intent("resumir_pagina")

        if any(p in t for p in ["explicar pagina", "me explica essa pagina", "explica essa pagina"]):
            return Intent("explicar_pagina")

        pesquisa = self._extrair_pesquisa_inteligente(t)
        if pesquisa:
            if any(p in t for p in ["abrir primeiro", "abre primeiro", "primeiro resultado"]):
                return Intent("pesquisa_abrir_primeiro", pesquisa)
            return Intent("pesquisa_inteligente", pesquisa)

        if any(p in t for p in ["comparar fontes", "comparar resultados"]):
            return Intent("comparar_pesquisa", t)

        if any(p in t for p in ["criar lembrete", "me lembra", "lembrete"]):
            return Intent("lembrete", texto)

        return Intent("comando_ou_conversa", texto, 0.5)

    def _extrair_modo(self, t: str) -> Optional[str]:
        modos = {
            "normal": ["modo normal", "modo padrao", "modo padrão"],
            "curto": ["modo curto", "resposta curta", "seja curto"],
            "detalhado": ["modo detalhado", "resposta detalhada", "explique melhor"],
            "professor": ["modo professor", "me ensina", "modo aula"],
            "tecnico": ["modo tecnico", "modo técnico", "resposta tecnica", "resposta técnica"],
            "casual": ["modo casual", "fala casual", "mais natural"],
            "programacao": ["modo programacao", "modo programação", "modo programador"],
            "produtividade": ["modo produtividade"],
            "leitura": ["modo leitura", "modo leitura de tela"],
            "estudo": ["modo estudo"],
            "reuniao": ["modo reuniao", "modo reunião"],
            "aula": ["modo aula"],
        }
        for modo, gatilhos in modos.items():
            if any(gatilho in t for gatilho in gatilhos):
                return modo
        return None

    def _extrair_pesquisa_inteligente(self, t: str) -> Optional[str]:
        if not any(p in t for p in ["pesquisa", "pesquisar", "procura", "procure", "busca", "busque"]):
            return None
        if not any(p in t for p in ["resume", "resuma", "me explica", "recomenda", "compara", "melhor", "fontes"]):
            return None

        match = re.search(
            r"(?:pesquisa(?:r)?|procura(?:r)?|procure|busca(?:r)?|busque)\s+(.+)",
            t,
        )
        if not match:
            return None
        consulta = match.group(1)
        consulta = re.sub(
            r"\s+e\s+(?:resume|resuma|me explica|compara|recomenda|abre primeiro|abrir primeiro).*$",
            "",
            consulta,
        )
        return consulta.strip()
