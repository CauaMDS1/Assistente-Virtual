"""
Controlador do Google Chrome via Selenium.
Gerencia abertura, navegação, abas e rolagem.
"""

import os
import socket
import subprocess
import time
from typing import Callable, Optional

from config import CHROME_PATHS, PORTA_DEBUG_CHROME
from dependencies import (
    SELENIUM_AVAILABLE, webdriver, ChromeOptions,
    ChromeService, By, Keys, ActionChains, ChromeDriverManager,
)


class ControladorNavegador:
    """Controla o Google Chrome via Selenium com depuração remota."""

    def __init__(self, log_cb: Optional[Callable] = None):
        self.log    = log_cb or print
        self.driver = None

    # ── Inicialização ──────────────────────────────────────────

    def _encontrar_chrome(self) -> Optional[str]:
        """Retorna o caminho do executável do Chrome, ou None."""
        for path in CHROME_PATHS:
            if os.path.exists(path):
                return path
        return None

    def _chrome_debug_ativo(self) -> bool:
        """Verifica se o Chrome já está escutando na porta de debug."""
        try:
            with socket.create_connection(("127.0.0.1", PORTA_DEBUG_CHROME), timeout=1):
                return True
        except OSError:
            return False

    def _abrir_chrome_debug(self) -> bool:
        """
        Encerra instâncias existentes do Chrome e abre uma nova com
        depuração remota ativa num perfil dedicado ao Jarvis.
        """
        chrome_path = self._encontrar_chrome()
        if not chrome_path:
            self.log("⚠ Chrome não encontrado. Instale o Google Chrome.", "erro")
            return False

        self.log(f"Chrome encontrado: {chrome_path}", "sistema")
        self.log("Fechando Chrome existente...", "sistema")

        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", "chrome.exe"],
                capture_output=True, timeout=5,
            )
        except Exception:
            pass
        time.sleep(3)

        perfil_jarvis = os.path.join(
            os.path.expandvars(r"%LOCALAPPDATA%"), "JarvisChrome"
        )
        self.log(f"Perfil: {perfil_jarvis}", "sistema")

        try:
            proc = subprocess.Popen(
                [
                    chrome_path,
                    f"--remote-debugging-port={PORTA_DEBUG_CHROME}",
                    f"--user-data-dir={perfil_jarvis}",
                    "--start-maximized",
                    "--no-first-run",
                    "--no-default-browser-check",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.log(f"Abrindo Chrome com debug na porta {PORTA_DEBUG_CHROME}...", "sistema")

            for i in range(40):
                time.sleep(0.5)
                elapsed = (i + 1) * 0.5
                if proc.poll() is not None:
                    self.log(
                        f"❌ Chrome encerrou inesperadamente (código {proc.returncode}).",
                        "erro",
                    )
                    return False
                try:
                    with socket.create_connection(
                        ("127.0.0.1", PORTA_DEBUG_CHROME), timeout=1
                    ):
                        self.log(f"✓ Porta de debug pronta em {elapsed:.1f}s!", "sucesso")
                        return True
                except OSError:
                    if i % 4 == 3:
                        self.log(f"  aguardando... {elapsed:.1f}s", "sistema")

            self.log("❌ Chrome não respondeu na porta de debug.", "erro")
            self.log("💡 Feche o Chrome manualmente e tente novamente.", "sistema")
            return False

        except Exception as exc:
            self.log(f"Erro ao iniciar Chrome: {exc}", "erro")
            return False

    def _iniciar(self) -> bool:
        """
        Conecta ao Chrome via depuração remota.
        Se não estiver aberto, abre primeiro.
        """
        if self.driver:
            try:
                _ = self.driver.title
                return True
            except Exception:
                self.driver = None

        if not SELENIUM_AVAILABLE:
            self.log(
                "⚠ Selenium não instalado — rode: pip install selenium webdriver-manager",
                "erro",
            )
            return False

        try:
            if not self._chrome_debug_ativo():
                self.log("Abrindo Chrome com depuração remota...", "sistema")
                if not self._abrir_chrome_debug():
                    return False
                time.sleep(2)

            opts = ChromeOptions()
            opts.add_experimental_option(
                "debuggerAddress", f"127.0.0.1:{PORTA_DEBUG_CHROME}"
            )
            svc = ChromeService(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=svc, options=opts)
            self.log("✓ Chrome conectado! Login e perfil mantidos.", "sucesso")
            return True

        except Exception as exc:
            self.log(f"Erro ao conectar ao Chrome: {exc}", "erro")
            self.log("💡 Feche o Chrome completamente e tente novamente.", "sistema")
            return False

    # ── Navegação ──────────────────────────────────────────────

    def abrir_url(self, url: str) -> str:
        if not self._iniciar():
            return "Não consegui abrir o Chrome."
        self.driver.get(url)
        return f"Abrindo {url}!"

    def nova_aba(self, url: str = "") -> str:
        if not self._iniciar():
            return "Chrome não está aberto."
        self.driver.execute_script("window.open(arguments[0]);", url or "about:blank")
        self.driver.switch_to.window(self.driver.window_handles[-1])
        return "Nova aba aberta!"

    def fechar_aba(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        try:
            self.driver.close()
            if self.driver.window_handles:
                self.driver.switch_to.window(self.driver.window_handles[-1])
                return "Aba fechada!"
            self.driver = None
            return "Última aba fechada. Chrome encerrado."
        except Exception as exc:
            return f"Erro ao fechar aba: {exc}"

    def proxima_aba(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        handles = self.driver.window_handles
        idx = handles.index(self.driver.current_window_handle)
        self.driver.switch_to.window(handles[(idx + 1) % len(handles)])
        return f"Trocando para aba: {self.driver.title[:40]}"

    def aba_anterior(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        handles = self.driver.window_handles
        idx = handles.index(self.driver.current_window_handle)
        self.driver.switch_to.window(handles[(idx - 1) % len(handles)])
        return f"Voltando para aba: {self.driver.title[:40]}"

    def voltar(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.back()
        return "Voltando página!"

    def avancar(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.forward()
        return "Avançando página!"

    def recarregar(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.refresh()
        return "Página recarregada!"

    def fechar_navegador(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.quit()
        self.driver = None
        return "Chrome fechado!"

    def titulo_pagina(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        return f"Você está em: {self.driver.title}"

    # ── Rolagem ────────────────────────────────────────────────

    def rolar_baixo(self, quantidade: int = 500) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.execute_script(f"window.scrollBy(0, {quantidade});")
        return "Rolando pra baixo!"

    def rolar_cima(self, quantidade: int = 500) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.execute_script(f"window.scrollBy(0, -{quantidade});")
        return "Rolando pra cima!"

    def rolar_topo(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.execute_script("window.scrollTo(0, 0);")
        return "Voltando pro topo!"

    def rolar_fim(self) -> str:
        if not self.driver:
            return "Chrome não está aberto."
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        return "Indo pro final da página!"

    # ── Pesquisa ───────────────────────────────────────────────

    def pesquisar_google(self, query: str) -> str:
        if not self._iniciar():
            return "Chrome não está aberto."
        url = f"https://google.com/search?q={query.replace(' ', '+')}"
        self.driver.get(url)
        return f"Pesquisando '{query}' no Google!"

    def pesquisar_youtube(self, query: str) -> str:
        if not self._iniciar():
            return "Chrome não está aberto."
        url = f"https://youtube.com/results?search_query={query.replace(' ', '+')}"
        self.driver.get(url)
        return f"Pesquisando '{query}' no YouTube!"

    def pesquisar_pagina(self, termo: str) -> str:
        """Ctrl+F para buscar dentro da página atual."""
        if not self.driver:
            return "Chrome não está aberto."
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            body.send_keys(Keys.CONTROL, "f")
            time.sleep(0.5)
            ActionChains(self.driver).send_keys(termo).perform()
            return f"Buscando '{termo}' na página!"
        except Exception as exc:
            return f"Erro ao buscar na página: {exc}"
