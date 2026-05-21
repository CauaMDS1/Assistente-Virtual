"""
Utilitários de texto para interpretação, fala e normalização.
"""

import re
import unicodedata
from difflib import get_close_matches
from typing import Iterable, Optional


ALIASES = {
    "zap": "whatsapp",
    "zap zap": "whatsapp",
    "whats": "whatsapp",
    "wpp": "whatsapp",
    "iu tube": "youtube",
    "you tube": "youtube",
    "iutube": "youtube",
    "grog": "groq",
    "grok": "groq",
    "vs code": "visual studio code",
    "vscode": "visual studio code",
    "navegador": "chrome",
    "internet": "chrome",
    "calendario": "agenda",
}


def remover_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto)
    return "".join(ch for ch in texto if unicodedata.category(ch) != "Mn")


def normalizar_comando(texto: str) -> str:
    texto = texto.strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    texto = remover_acentos(texto)
    texto = re.sub(r"^jarvis[\s,.;:-]+", "", texto).strip()
    for origem, destino in ALIASES.items():
        origem_norm = remover_acentos(origem)
        destino_norm = remover_acentos(destino)
        texto = re.sub(fr"\b{re.escape(origem_norm)}\b", destino_norm, texto)
    return texto


def parecido_com(texto: str, opcoes: Iterable[str], corte: float = 0.78) -> Optional[str]:
    texto = normalizar_comando(texto)
    normalizadas = {normalizar_comando(opcao): opcao for opcao in opcoes}
    matches = get_close_matches(texto, normalizadas.keys(), n=1, cutoff=corte)
    if not matches:
        return None
    return normalizadas[matches[0]]


def limpar_para_tts(texto: str, limite: int = 1200) -> str:
    """Remove marcações e encurta conteúdo para ficar natural na voz."""
    texto = texto or ""
    texto = re.sub(r"https?://\S+", " link ", texto)
    texto = re.sub(r"`{1,3}.*?`{1,3}", " ", texto, flags=re.S)
    texto = re.sub(r"[*_#>|{}\[\]]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) <= limite:
        return texto
    corte = texto[:limite].rsplit(".", 1)[0].strip()
    return (corte or texto[:limite]).strip() + ". Posso continuar se você quiser."


def dividir_fala(texto: str, tamanho: int = 260) -> list[str]:
    """Divide resposta longa em blocos menores para o TTS soar menos robótico."""
    texto = limpar_para_tts(texto)
    frases = re.split(r"(?<=[.!?])\s+", texto)
    blocos: list[str] = []
    atual = ""
    for frase in frases:
        if not frase:
            continue
        if len(atual) + len(frase) + 1 <= tamanho:
            atual = f"{atual} {frase}".strip()
        else:
            if atual:
                blocos.append(atual)
            atual = frase
    if atual:
        blocos.append(atual)
    return blocos or [texto]
