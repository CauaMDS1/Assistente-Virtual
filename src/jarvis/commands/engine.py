"""
Motor de interpretação e execução de comandos de voz.
Trata hora/data, navegador, apps, sistema e piadas.
"""

import datetime
import os
import random
import re
import subprocess
import time
import webbrowser
from pathlib import Path
from typing import Callable, Optional

from jarvis.browser.controller import ControladorNavegador
from jarvis.config.settings import APPS_WINDOWS, SITES
from jarvis.dependencies import SELENIUM_AVAILABLE
from jarvis.core.text_utils import normalizar_comando, parecido_com


JANELA_CONFIRMACAO_SEGUNDOS = 30

PROCESSOS_PERMITIDOS = {
    "bloco de notas": "notepad.exe",
    "notepad": "notepad.exe",
    "calculadora": "CalculatorApp.exe",
    "paint": "mspaint.exe",
    "spotify": "Spotify.exe",
    "discord": "Discord.exe",
    "vlc": "vlc.exe",
    "telegram": "Telegram.exe",
    "obs": "obs64.exe",
    "obs studio": "obs64.exe",
}


class MotorComandos:
    """Interpreta texto de comando e executa a ação correspondente."""

    def __init__(self, log_callback: Optional[Callable] = None):
        self.log       = log_callback or print
        self.navegador = ControladorNavegador(log_callback)
        self._acao_pendente: Optional[str] = None
        self._acao_pendente_expira = 0.0

    # ── Execução principal ─────────────────────────────────────

    def executar(self, texto: str) -> Optional[str]:
        """
        Tenta executar um comando local.
        Retorna string com resultado, ou None se não reconhecido.
        """
        t = self._normalizar_texto(texto)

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

    def _normalizar_texto(self, texto: str) -> str:
        return normalizar_comando(texto)

    # ── Hora e data ────────────────────────────────────────────

    def _cmd_data_hora(self, t: str) -> Optional[str]:
        if any(p in t for p in ["que horas", "horas sao", "hora certa"]):
            agora = datetime.datetime.now().strftime("%H:%M")
            return f"São {agora}."

        if any(p in t for p in ["que dia", "data de hoje", "dia e hoje"]):
            hoje = datetime.datetime.now().strftime("%d/%m/%Y")
            return f"Hoje é {hoje}."

        return None

    # ── Navegador: pesquisas ───────────────────────────────────

    def _cmd_navegador_pesquisa(self, t: str) -> Optional[str]:
        verbo_busca = r"(?:pesquisa(?:r)?|procura(?:r)?|procure|busca(?:r)?|busque)"

        # YouTube
        m = re.search(fr"{verbo_busca} (.+?) no youtube", t)
        if not m:
            m = re.search(fr"(?:no youtube|youtube).*?{verbo_busca} (.+)", t)
        if not m:
            m = re.search(fr"{verbo_busca} no youtube (.+)", t)
        if m:
            return self.navegador.pesquisar_youtube(m.group(1).strip())

        # Google
        m = re.search(fr"{verbo_busca} (.+?) no google", t)
        if not m:
            m = re.search(fr"{verbo_busca} no google (.+)", t)
        if m:
            return self.navegador.pesquisar_google(m.group(1).strip())

        # Busca dentro da página
        m = re.search(
            r"(?:busca|procura|acha|encontra|pesquisa) (?:na pagina) (.+)", t
        )
        if m:
            return self.navegador.pesquisar_pagina(m.group(1).strip())

        # Pesquisa genérica (Google) — deve vir por último
        m = re.search(fr"{verbo_busca} (.+)", t)
        if m:
            return self.navegador.pesquisar_google(m.group(1).strip())

        return None

    # ── Navegador: abas ────────────────────────────────────────

    def _cmd_navegador_abas(self, t: str) -> Optional[str]:
        if any(p in t for p in ["fechar aba", "fecha aba", "fechar essa aba"]):
            return self.navegador.fechar_aba()

        if any(p in t for p in ["nova aba", "abre aba", "abrir aba"]):
            return self.navegador.nova_aba()

        if any(p in t for p in ["proxima aba", "trocar aba", "passa aba"]):
            return self.navegador.proxima_aba()

        if any(p in t for p in ["aba anterior", "aba de antes", "volta aba"]):
            return self.navegador.aba_anterior()

        return None

    # ── Navegador: navegação ───────────────────────────────────

    def _cmd_navegador_navegacao(self, t: str) -> Optional[str]:
        if any(p in t for p in [
            "voltar pagina", "pagina anterior"
        ]):
            return self.navegador.voltar()

        if any(p in t for p in [
            "avancar pagina", "proxima pagina"
        ]):
            return self.navegador.avancar()

        if any(p in t for p in ["recarregar", "atualizar pagina", "f5", "dar refresh"]):
            return self.navegador.recarregar()

        if any(p in t for p in [
            "fechar navegador", "fechar chrome", "fecha o chrome"
        ]):
            return self.navegador.fechar_navegador()

        if any(p in t for p in ["que pagina", "qual pagina", "onde estou", "qual site"]):
            return self.navegador.titulo_pagina()

        return None

    # ── Navegador: rolagem ─────────────────────────────────────

    def _cmd_navegador_rolagem(self, t: str) -> Optional[str]:
        if any(p in t for p in [
            "rolar baixo", "rola pra baixo", "descer pagina",
            "scroll down", "desce", "descer",
        ]):
            qtd = 800 if "muito" in t else 400
            return self.navegador.rolar_baixo(qtd)

        if any(p in t for p in [
            "rolar cima", "rola pra cima", "subir pagina",
            "scroll up", "sobe", "subir",
        ]):
            qtd = 800 if "muito" in t else 400
            return self.navegador.rolar_cima(qtd)

        if any(p in t for p in [
            "ir pro topo", "voltar ao topo", "topo da pagina", "comeco da pagina"
        ]):
            return self.navegador.rolar_topo()

        if any(p in t for p in [
            "ir pro final", "final da pagina", "fim da pagina"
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
        if any(p in t for p in verbos_acesso):
            alvo = t
            for verbo in verbos_acesso:
                alvo = alvo.replace(verbo, "")
            alvo = alvo.strip()
            site = parecido_com(alvo, SITES.keys(), corte=0.72)
            if site:
                return self._abrir_site(site, SITES[site])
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
        if any(p in t for p in verbos_abrir):
            alvo = t
            for verbo in verbos_abrir:
                alvo = alvo.replace(verbo, "")
            alvo = alvo.strip()
            app = parecido_com(alvo, APPS_WINDOWS.keys(), corte=0.72)
            if app:
                return self._abrir_app(app, APPS_WINDOWS[app])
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
                subprocess.Popen(["cmd", "/c", "start", "", cmd])
            return f"Abrindo {nome.title()}!"
        except Exception as exc:
            self.log(f"Erro ao abrir app {nome}: {exc}", "erro")
            return f"Não consegui abrir {nome.title()}. Verifique o caminho do app."

    # ── Volume ─────────────────────────────────────────────────

    def _cmd_volume(self, t: str) -> Optional[str]:
        if "aumentar volume" in t or "volume maior" in t:
            return self._executar_nircmd(["changesysvolume", "5000"], "Volume aumentado!")

        if "diminuir volume" in t or "volume menor" in t:
            return self._executar_nircmd(["changesysvolume", "-5000"], "Volume diminuído!")

        if "mudo" in t or "silenciar" in t:
            return self._executar_nircmd(["mutesysvolume", "1"], "Som silenciado!")

        return None

    def _executar_nircmd(self, args: list[str], sucesso: str) -> str:
        try:
            subprocess.run(["nircmd.exe", *args], capture_output=True, timeout=5)
            return sucesso
        except FileNotFoundError:
            return "Não encontrei o nircmd.exe. Instale ou coloque ele no PATH para controlar volume."
        except Exception as exc:
            self.log(f"Erro ao executar nircmd: {exc}", "erro")
            return "Não consegui alterar o volume agora."

    # ── Sistema ────────────────────────────────────────────────

    def _cmd_sistema(self, t: str) -> Optional[str]:
        if "cancelar desligamento" in t or "cancelar reinicializacao" in t:
            self._acao_pendente = None
            try:
                subprocess.run(["shutdown", "/a"], capture_output=True, timeout=5)
            except Exception:
                pass
            return "Comando de desligamento ou reinicialização cancelado."

        if "confirmar desligar" in t:
            return self._confirmar_acao_sistema("desligar")

        if "confirmar reiniciar" in t:
            return self._confirmar_acao_sistema("reiniciar")

        if "desligar computador" in t:
            self._registrar_acao_pendente("desligar")
            return "Para desligar, diga confirmar desligar nos próximos 30 segundos."

        if "reiniciar computador" in t:
            self._registrar_acao_pendente("reiniciar")
            return "Para reiniciar, diga confirmar reiniciar nos próximos 30 segundos."

        if "bloquear" in t and "tela" in t:
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
            return "Tela bloqueada!"

        if "fechar" in t and "programa" in t:
            m = re.search(r"(?:fechar|encerrar) programa (.+)", t)
            alvo = m.group(1).strip() if m else ""
            processo = self._resolver_processo_permitido(alvo)
            if not processo:
                return "Por segurança, só fecho programas conhecidos. Tente: fechar programa bloco de notas."
            try:
                subprocess.run(["taskkill", "/F", "/IM", processo], capture_output=True, timeout=5)
                return f"Tentando fechar {alvo}."
            except Exception as exc:
                self.log(f"Erro ao fechar programa {alvo}: {exc}", "erro")
                return f"Não consegui fechar {alvo} agora."

        return None

    def _registrar_acao_pendente(self, acao: str):
        self._acao_pendente = acao
        self._acao_pendente_expira = time.time() + JANELA_CONFIRMACAO_SEGUNDOS

    def _confirmar_acao_sistema(self, acao: str) -> str:
        if self._acao_pendente != acao or time.time() > self._acao_pendente_expira:
            return f"Não há pedido recente para {acao}. Peça de novo primeiro."

        self._acao_pendente = None
        try:
            if acao == "desligar":
                subprocess.Popen(["shutdown", "/s", "/t", "10"])
                return "Desligamento confirmado para daqui a 10 segundos."
            if acao == "reiniciar":
                subprocess.Popen(["shutdown", "/r", "/t", "10"])
                return "Reinicialização confirmada para daqui a 10 segundos."
        except Exception as exc:
            self.log(f"Erro ao confirmar {acao}: {exc}", "erro")
        return f"Não consegui confirmar {acao} agora."

    def _resolver_processo_permitido(self, alvo: str) -> Optional[str]:
        alvo = re.sub(r"[^a-z0-9 ._-]", "", alvo.lower()).strip()
        if not alvo:
            return None
        if alvo in PROCESSOS_PERMITIDOS:
            return PROCESSOS_PERMITIDOS[alvo]
        processos_por_nome = {valor.lower(): valor for valor in PROCESSOS_PERMITIDOS.values()}
        if alvo.endswith(".exe") and alvo in processos_por_nome:
            return processos_por_nome[alvo]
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
            subprocess.Popen(["explorer.exe"])
            return "Abrindo o Explorador de Arquivos!"

        if any(p in t for p in ["abrir primeiro resultado", "abrir resultado da pesquisa"]):
            return self.navegador.abrir_resultado_google(1)

        # Piadas
        if "piada" in t or "me faz rir" in t:
            piadas = [
                "Por que o computador foi ao médico? Porque estava com vírus!",
                "O que o zero disse para o oito? Que cinto bonito!",
                "Por que os programadores preferem o escuro? Porque a luz atrai bugs!",
            ]
            return random.choice(piadas)

        return None
