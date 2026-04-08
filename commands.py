"""
Motor de interpretação e execução de comandos de voz.
Trata hora/data, navegador, apps, sistema e piadas.
"""

import datetime
import os
import random
import re
import subprocess
import webbrowser
from pathlib import Path
from typing import Callable, Optional

from browser import ControladorNavegador
from config import APPS_WINDOWS, SITES
from dependencies import SELENIUM_AVAILABLE


class MotorComandos:
    """Interpreta texto de comando e executa a ação correspondente."""

    def __init__(self, log_callback: Optional[Callable] = None):
        self.log       = log_callback or print
        self.navegador = ControladorNavegador(log_callback)

    # ── Execução principal ─────────────────────────────────────

    def executar(self, texto: str) -> Optional[str]:
        """
        Tenta executar um comando local.
        Retorna string com resultado, ou None se não reconhecido.
        """
        t = texto.lower().strip()

        resultado = (
            self._cmd_data_hora(t)
            or self._cmd_navegador_pesquisa(t)
            or self._cmd_navegador_abas(t)
            or self._cmd_navegador_navegacao(t)
            or self._cmd_navegador_rolagem(t)
            or self._cmd_sites(t)
            or self._cmd_apps(t)
            or self._cmd_volume(t)
            or self._cmd_sistema(t)
            or self._cmd_extras(t)
        )
        return resultado

    # ── Hora e data ────────────────────────────────────────────

    def _cmd_data_hora(self, t: str) -> Optional[str]:
        if any(p in t for p in ["que horas", "horas são", "hora certa"]):
            agora = datetime.datetime.now().strftime("%H:%M")
            return f"São {agora}."

        if any(p in t for p in ["que dia", "data de hoje", "dia é hoje"]):
            hoje = datetime.datetime.now().strftime("%d/%m/%Y")
            return f"Hoje é {hoje}."

        return None

    # ── Navegador: pesquisas ───────────────────────────────────

    def _cmd_navegador_pesquisa(self, t: str) -> Optional[str]:
        # YouTube
        m = re.search(r"pesquisa(?:r)? (.+?) no youtube", t)
        if not m:
            m = re.search(r"(?:no youtube|youtube).*?pesquisa(?:r)? (.+)", t)
        if not m:
            m = re.search(r"pesquisa(?:r)? no youtube (.+)", t)
        if m:
            return self.navegador.pesquisar_youtube(m.group(1).strip())

        # Google
        m = re.search(r"pesquisa(?:r)? (.+?) no google", t)
        if not m:
            m = re.search(r"pesquisa(?:r)? no google (.+)", t)
        if m:
            return self.navegador.pesquisar_google(m.group(1).strip())

        # Busca dentro da página
        m = re.search(
            r"(?:busca|procura|acha|encontra|pesquisa) (?:na pagina|na página) (.+)", t
        )
        if m:
            return self.navegador.pesquisar_pagina(m.group(1).strip())

        # Pesquisa genérica (Google) — deve vir por último
        m = re.search(r"pesquisa(?:r)? (.+)", t)
        if m:
            return self.navegador.pesquisar_google(m.group(1).strip())

        return None

    # ── Navegador: abas ────────────────────────────────────────

    def _cmd_navegador_abas(self, t: str) -> Optional[str]:
        if any(p in t for p in ["fechar aba", "fecha aba", "fechar essa aba"]):
            return self.navegador.fechar_aba()

        if any(p in t for p in ["nova aba", "abre aba", "abrir aba"]):
            return self.navegador.nova_aba()

        if any(p in t for p in ["próxima aba", "proxima aba", "trocar aba", "passa aba"]):
            return self.navegador.proxima_aba()

        if any(p in t for p in ["aba anterior", "aba de antes", "volta aba"]):
            return self.navegador.aba_anterior()

        return None

    # ── Navegador: navegação ───────────────────────────────────

    def _cmd_navegador_navegacao(self, t: str) -> Optional[str]:
        if any(p in t for p in [
            "voltar página", "voltar pagina", "página anterior", "pagina anterior"
        ]):
            return self.navegador.voltar()

        if any(p in t for p in [
            "avançar página", "avancar pagina", "próxima página"
        ]):
            return self.navegador.avancar()

        if any(p in t for p in ["recarregar", "atualizar página", "f5", "dar refresh"]):
            return self.navegador.recarregar()

        if any(p in t for p in [
            "fechar navegador", "fechar chrome", "fecha o chrome"
        ]):
            return self.navegador.fechar_navegador()

        if any(p in t for p in ["que página", "qual página", "onde estou", "qual site"]):
            return self.navegador.titulo_pagina()

        return None

    # ── Navegador: rolagem ─────────────────────────────────────

    def _cmd_navegador_rolagem(self, t: str) -> Optional[str]:
        if any(p in t for p in [
            "rolar baixo", "rola pra baixo", "descer página",
            "scroll down", "desce", "descer",
        ]):
            qtd = 800 if "muito" in t else 400
            return self.navegador.rolar_baixo(qtd)

        if any(p in t for p in [
            "rolar cima", "rola pra cima", "subir página",
            "scroll up", "sobe", "subir",
        ]):
            qtd = 800 if "muito" in t else 400
            return self.navegador.rolar_cima(qtd)

        if any(p in t for p in [
            "ir pro topo", "voltar ao topo", "topo da página", "começo da página"
        ]):
            return self.navegador.rolar_topo()

        if any(p in t for p in [
            "ir pro final", "final da página", "fim da página"
        ]):
            return self.navegador.rolar_fim()

        return None

    # ── Sites ──────────────────────────────────────────────────

    def _cmd_sites(self, t: str) -> Optional[str]:
        verbos_acesso = ["abr", "entr", "vai", "vai para", "acess"]
        for nome, url in SITES.items():
            if nome in t and any(p in t for p in verbos_acesso):
                return self._abrir_site(nome, url)
            if t.strip() in (nome, f"abrir {nome}"):
                return self._abrir_site(nome, url)
        return None

    def _abrir_site(self, nome: str, url: str) -> str:
        if SELENIUM_AVAILABLE:
            return self.navegador.abrir_url(url)
        webbrowser.open(url)
        return f"Abrindo {nome.capitalize()}!"

    # ── Aplicativos ────────────────────────────────────────────

    def _cmd_apps(self, t: str) -> Optional[str]:
        verbos_abrir = ["abr", "inicia", "roda", "exec", "abre"]
        for nome, cmd in APPS_WINDOWS.items():
            if nome in t and any(p in t for p in verbos_abrir):
                return self._abrir_app(nome, cmd)
        return None

    def _abrir_app(self, nome: str, cmd: str) -> str:
        try:
            if nome in ("valorant", "riot") and os.path.exists(cmd):
                subprocess.Popen(
                    [cmd, "--launch-product=valorant", "--launch-patchline=live"]
                )
                return "Abrindo Valorant! Boa partida!"

            if os.path.exists(cmd) or "\\" in cmd or "/" in cmd:
                subprocess.Popen([cmd])
            else:
                os.system(f"start {cmd}")
            return f"Abrindo {nome.title()}!"
        except Exception:
            return f"Não consegui abrir {nome.title()}. Verifique o caminho do app."

    # ── Volume ─────────────────────────────────────────────────

    def _cmd_volume(self, t: str) -> Optional[str]:
        if "aumentar volume" in t or "volume maior" in t:
            os.system("nircmd.exe changesysvolume 5000")
            return "Volume aumentado!"

        if "diminuir volume" in t or "volume menor" in t:
            os.system("nircmd.exe changesysvolume -5000")
            return "Volume diminuído!"

        if "mudo" in t or "silenciar" in t:
            os.system("nircmd.exe mutesysvolume 1")
            return "Som silenciado!"

        return None

    # ── Sistema ────────────────────────────────────────────────

    def _cmd_sistema(self, t: str) -> Optional[str]:
        if "desligar computador" in t:
            return "⚠️ Para desligar, diga 'confirmar desligar' (função de segurança ativa)."

        if "reiniciar computador" in t:
            return "⚠️ Para reiniciar, diga 'confirmar reiniciar' (função de segurança ativa)."

        if "bloquear" in t and "tela" in t:
            os.system("rundll32.exe user32.dll,LockWorkStation")
            return "Tela bloqueada!"

        if "fechar" in t and "programa" in t:
            prog = t.split("fechar")[-1].strip()
            os.system(f"taskkill /f /im {prog}.exe")
            return "Tentando fechar o programa..."

        return None

    # ── Extras ─────────────────────────────────────────────────

    def _cmd_extras(self, t: str) -> Optional[str]:
        # Screenshot
        if any(p in t for p in ["captura de tela", "printscreen", "print screen"]):
            pasta = Path.home() / "Pictures"
            pasta.mkdir(exist_ok=True)
            nome_arq = pasta / f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            try:
                import pyautogui
                pyautogui.screenshot(str(nome_arq))
                return f"Screenshot salvo em {nome_arq}!"
            except ImportError:
                return "Instale pyautogui para tirar screenshots."

        # Explorador de arquivos
        if "abrir pasta" in t or "explorador de arquivos" in t:
            subprocess.Popen("explorer.exe")
            return "Abrindo o Explorador de Arquivos!"

        # Piadas
        if "piada" in t or "me faz rir" in t:
            piadas = [
                "Por que o computador foi ao médico? Porque estava com vírus!",
                "O que o zero disse para o oito? Que cinto bonito!",
                "Por que os programadores preferem o escuro? Porque a luz atrai bugs!",
            ]
            return random.choice(piadas)

        return None
