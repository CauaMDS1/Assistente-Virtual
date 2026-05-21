"""
Leitura e gravação segura das configurações do Jarvis.

A API key nunca é gravada no JSON de configuração. A ordem de leitura é:
1. variável de ambiente GROQ_API_KEY;
2. cofre do sistema via keyring, quando disponível;
3. chave antiga em texto puro, apenas para migração manual.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from jarvis.config.settings import CONFIG_FILE

SERVICE_NAME = "AssistenteVirtualJarvis"
ACCOUNT_NAME = "groq_api_key"
ENV_GROQ_API_KEY = "GROQ_API_KEY"

try:
    import keyring
    KEYRING_AVAILABLE = True
except ImportError:
    keyring = None
    KEYRING_AVAILABLE = False


def carregar_config() -> Dict[str, Any]:
    """Carrega preferências não sensíveis da interface."""
    caminho = Path(CONFIG_FILE)
    if not caminho.exists():
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(dados, dict):
        return {}
    return dados


def salvar_config(config: Dict[str, Any]) -> None:
    """Salva apenas preferências não sensíveis."""
    dados = dict(config)
    dados.pop("groq_api_key", None)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def carregar_api_key() -> Tuple[str, str]:
    """Retorna a API key e a origem usada: env, keyring, legacy ou empty."""
    env_key = os.getenv(ENV_GROQ_API_KEY, "").strip()
    if env_key:
        return env_key, "env"

    if KEYRING_AVAILABLE:
        try:
            saved = keyring.get_password(SERVICE_NAME, ACCOUNT_NAME)
            if saved:
                return saved.strip(), "keyring"
        except Exception:
            pass

    cfg = carregar_config()
    legacy = str(cfg.get("groq_api_key", "")).strip()
    if legacy:
        return legacy, "legacy"

    return "", "empty"


def salvar_api_key(api_key: str) -> Optional[str]:
    """Salva a API key no cofre do sistema, quando disponível."""
    api_key = api_key.strip()
    if not api_key:
        apagar_api_key()
        return None
    if not KEYRING_AVAILABLE:
        return "Instale keyring para salvar a API key com segurança."
    try:
        keyring.set_password(SERVICE_NAME, ACCOUNT_NAME, api_key)
        return None
    except Exception as exc:
        return f"Não consegui salvar a API key no cofre do sistema: {exc}"


def apagar_api_key() -> None:
    """Remove a API key do cofre do sistema, se existir."""
    if not KEYRING_AVAILABLE:
        return
    try:
        keyring.delete_password(SERVICE_NAME, ACCOUNT_NAME)
    except Exception:
        pass
