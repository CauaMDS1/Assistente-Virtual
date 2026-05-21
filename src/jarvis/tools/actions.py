"""Ferramentas padrão do Jarvis."""

import os
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from typing import Any

from jarvis.config.settings import AGENDA_FILE, ALLOWED_FILE_ROOTS, NOTES_DIR, SITES
from jarvis.tools.permissions import PermissionLevel
from jarvis.tools.registry import ToolDefinition, ToolRegistry


TEXT_EXTENSIONS = {".txt", ".md", ".py", ".json", ".csv", ".log", ".ini", ".yaml", ".yml"}


def _sanitize_filename(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_. -]", "_", name.strip())
    return name[:80] or "nota"


def _allowed_roots() -> list[Path]:
    roots = []
    for root in ALLOWED_FILE_ROOTS:
        try:
            roots.append(Path(root).expanduser().resolve())
        except OSError:
            pass
    return roots


def _is_allowed_path(path: Path) -> bool:
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        return False
    return any(
        resolved == root or root in resolved.parents
        for root in _allowed_roots()
    )


def _find_files(query: str, limit: int = 8) -> list[Path]:
    query_norm = query.lower().strip()
    if not query_norm:
        return []
    results: list[Path] = []
    for root in _allowed_roots():
        if not root.exists():
            continue
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "node_modules", ".venv"}]
            for filename in files:
                if query_norm in filename.lower():
                    path = Path(current) / filename
                    if _is_allowed_path(path):
                        results.append(path)
                        if len(results) >= limit:
                            return results
    return results


def _read_text_file(path: Path, limit: int = 12000) -> str:
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return "Esse tipo de arquivo ainda não tem leitura segura implementada."
    if not _is_allowed_path(path):
        return "Caminho fora das pastas permitidas."
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError as exc:
        return f"Não consegui ler o arquivo: {exc}"


def create_default_registry(assistant) -> ToolRegistry:
    registry = ToolRegistry()

    def search_web(args: dict[str, Any]) -> str:
        return assistant._pesquisa_inteligente(str(args.get("query", "")))

    def open_first_result(args: dict[str, Any]) -> str:
        return assistant._pesquisar_abrir_primeiro_e_resumir(str(args.get("query", "")))

    def read_page(args: dict[str, Any]) -> str:
        return assistant._ler_pagina()

    def summarize_page(args: dict[str, Any]) -> str:
        return assistant._ler_pagina(resumir=True)

    def explain_page(args: dict[str, Any]) -> str:
        return assistant._ler_pagina(explicar=True)

    def open_site(args: dict[str, Any]) -> str:
        site = str(args.get("site", "")).lower().strip()
        if site in SITES:
            return assistant.motor.executar(f"abrir {site}") or f"Não consegui abrir {site}."
        url = str(args.get("url", "")).strip()
        if url.startswith(("http://", "https://")):
            return assistant.motor.navegador.abrir_url(url)
        return "Informe um site conhecido ou uma URL http/https."

    def open_app(args: dict[str, Any]) -> str:
        app = str(args.get("app", "")).strip()
        return assistant.motor.executar(f"abrir {app}") or f"Não encontrei o app {app}."

    def close_app(args: dict[str, Any]) -> str:
        app = str(args.get("app", "")).strip()
        return assistant.motor.executar(f"fechar programa {app}") or f"Não consegui fechar {app}."

    def lock_screen(args: dict[str, Any]) -> str:
        return assistant.motor.executar("bloquear tela") or "Não consegui bloquear a tela."

    def shutdown(args: dict[str, Any]) -> str:
        subprocess.Popen(["shutdown", "/s", "/t", "10"])
        return "Desligamento agendado para daqui a 10 segundos."

    def restart(args: dict[str, Any]) -> str:
        subprocess.Popen(["shutdown", "/r", "/t", "10"])
        return "Reinicialização agendada para daqui a 10 segundos."

    def find_file(args: dict[str, Any]) -> str:
        query = str(args.get("query", ""))
        files = _find_files(query)
        if not files:
            return "Não encontrei arquivos com esse nome nas pastas permitidas."
        return "Arquivos encontrados: " + "; ".join(str(path) for path in files)

    def open_file(args: dict[str, Any]) -> str:
        path_text = str(args.get("path", "")).strip()
        path = Path(path_text).expanduser()
        if not path.exists():
            matches = _find_files(path_text, limit=1)
            if not matches:
                return "Não encontrei esse arquivo."
            path = matches[0]
        if not _is_allowed_path(path):
            return "Caminho fora das pastas permitidas."
        os.startfile(path)
        return f"Abrindo arquivo: {path}."

    def summarize_file(args: dict[str, Any]) -> str:
        path_text = str(args.get("path", "") or args.get("query", "")).strip()
        path = Path(path_text).expanduser()
        if not path.exists():
            matches = _find_files(path_text, limit=1)
            if not matches:
                return "Não encontrei esse arquivo para resumir."
            path = matches[0]
        text = _read_text_file(path)
        return assistant._resumir_texto_com_groq(
            path.name,
            text,
            "Resuma este arquivo e destaque pontos importantes.",
        )

    def rename_file(args: dict[str, Any]) -> str:
        path = Path(str(args.get("path", ""))).expanduser()
        new_name = _sanitize_filename(str(args.get("new_name", "")))
        if not path.exists():
            return "Arquivo original não encontrado."
        if not _is_allowed_path(path):
            return "Caminho fora das pastas permitidas."
        target = path.with_name(new_name)
        if target.exists():
            return "Já existe um arquivo com esse nome."
        path.rename(target)
        return f"Arquivo renomeado para {target}."

    def move_file(args: dict[str, Any]) -> str:
        path = Path(str(args.get("path", ""))).expanduser()
        target_dir = Path(str(args.get("target_dir", ""))).expanduser()
        if not path.exists() or not target_dir.exists():
            return "Arquivo ou pasta de destino não encontrados."
        if not _is_allowed_path(path) or not _is_allowed_path(target_dir):
            return "Origem ou destino fora das pastas permitidas."
        target = target_dir / path.name
        shutil.move(str(path), str(target))
        return f"Arquivo movido para {target}."

    def create_note(args: dict[str, Any]) -> str:
        NOTES_DIR.mkdir(parents=True, exist_ok=True)
        title = _sanitize_filename(str(args.get("title", "nota")))
        content = str(args.get("content", "")).strip()
        path = NOTES_DIR / f"{title}.md"
        path.write_text(content + "\n", encoding="utf-8")
        return f"Nota criada em {path}."

    def list_notes(args: dict[str, Any]) -> str:
        NOTES_DIR.mkdir(parents=True, exist_ok=True)
        notes = sorted(NOTES_DIR.glob("*.md"))
        if not notes:
            return "Nenhuma nota encontrada."
        return "Notas: " + "; ".join(note.stem for note in notes[:20])

    def read_note(args: dict[str, Any]) -> str:
        title = _sanitize_filename(str(args.get("title", "")))
        path = NOTES_DIR / f"{title}.md"
        if not path.exists():
            return "Não encontrei essa nota."
        return _read_text_file(path, limit=2500)

    def create_reminder(args: dict[str, Any]) -> str:
        return assistant._criar_lembrete(str(args.get("text", "")))

    def create_event(args: dict[str, Any]) -> str:
        title = str(args.get("title", "")).strip()
        when = str(args.get("when", "")).strip()
        if not title:
            return "Informe o título do evento."
        events = []
        if AGENDA_FILE.exists():
            try:
                events = json.loads(AGENDA_FILE.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                events = []
        events.append({"title": title, "when": when, "created_at": time.strftime("%Y-%m-%d %H:%M:%S")})
        AGENDA_FILE.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")
        return f"Evento criado: {title} {when}."

    def list_events(args: dict[str, Any]) -> str:
        if not AGENDA_FILE.exists():
            return "Agenda local vazia."
        try:
            events = json.loads(AGENDA_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return "Não consegui ler a agenda local."
        if not events:
            return "Agenda local vazia."
        return "Agenda: " + "; ".join(f"{e.get('when', '')} - {e.get('title', '')}" for e in events[-10:])

    def export_history(args: dict[str, Any]) -> str:
        return assistant._exportar_historico()

    def memory_list(args: dict[str, Any]) -> str:
        facts = assistant.memoria.listar_fatos()
        return "Memória vazia." if not facts else "Memórias: " + "; ".join(facts)

    def memory_add(args: dict[str, Any]) -> str:
        text = str(args.get("text", "")).strip()
        if not text:
            return "Informe o que devo memorizar."
        assistant.memoria.tentar_extrair(text)
        return "Memória atualizada."

    def memory_search(args: dict[str, Any]) -> str:
        query = str(args.get("query", "")).strip()
        results = assistant.memoria.buscar(query)
        return "Não encontrei nada na memória." if not results else "Encontrei: " + "; ".join(results)

    def memory_forget(args: dict[str, Any]) -> str:
        query = str(args.get("query", "")).strip()
        if not query:
            return "Diga o que devo esquecer."
        removed = assistant.memoria.esquecer(query)
        return f"Removi {removed} memória(s)."

    def browser_click(args: dict[str, Any]) -> str:
        return assistant.motor.navegador.clicar_texto(str(args.get("text", "")))

    def browser_fill(args: dict[str, Any]) -> str:
        return assistant.motor.navegador.preencher_campo(
            str(args.get("field", "")),
            str(args.get("value", "")),
        )

    def analyze_project(args: dict[str, Any]) -> str:
        root = Path.cwd()
        files = [
            path for path in root.rglob("*")
            if path.is_file()
            and ".git" not in path.parts
            and "__pycache__" not in path.parts
            and ".venv" not in path.parts
        ]
        py_files = [path for path in files if path.suffix == ".py"]
        summary = (
            f"Projeto em {root}. "
            f"{len(files)} arquivos rastreáveis no diretório, {len(py_files)} Python. "
            "Principais arquivos: "
            + ", ".join(str(path.relative_to(root)) for path in files[:20])
        )
        return summary

    tools = [
        ToolDefinition("search_web", "pesquisar na web e sintetizar resultados", PermissionLevel.SAFE, search_web),
        ToolDefinition("open_first_result", "abrir o primeiro resultado da pesquisa", PermissionLevel.MEDIUM, open_first_result),
        ToolDefinition("read_page", "ler a página atual do Chrome", PermissionLevel.SAFE, read_page),
        ToolDefinition("summarize_page", "resumir a página atual do Chrome", PermissionLevel.SAFE, summarize_page),
        ToolDefinition("explain_page", "explicar a página atual do Chrome", PermissionLevel.SAFE, explain_page),
        ToolDefinition("open_site", "abrir site ou URL", PermissionLevel.MEDIUM, open_site),
        ToolDefinition("open_app", "abrir aplicativo permitido", PermissionLevel.MEDIUM, open_app),
        ToolDefinition("close_app", "fechar aplicativo permitido", PermissionLevel.HIGH, close_app),
        ToolDefinition("lock_screen", "bloquear a tela do Windows", PermissionLevel.HIGH, lock_screen),
        ToolDefinition("shutdown", "desligar o computador", PermissionLevel.CRITICAL, shutdown),
        ToolDefinition("restart", "reiniciar o computador", PermissionLevel.CRITICAL, restart),
        ToolDefinition("find_file", "localizar arquivos nas pastas permitidas", PermissionLevel.SAFE, find_file),
        ToolDefinition("open_file", "abrir arquivo nas pastas permitidas", PermissionLevel.HIGH, open_file),
        ToolDefinition("summarize_file", "resumir arquivo de texto permitido", PermissionLevel.SAFE, summarize_file),
        ToolDefinition("rename_file", "renomear arquivo permitido", PermissionLevel.HIGH, rename_file),
        ToolDefinition("move_file", "mover arquivo permitido", PermissionLevel.HIGH, move_file),
        ToolDefinition("create_note", "criar nota local", PermissionLevel.MEDIUM, create_note),
        ToolDefinition("list_notes", "listar notas locais", PermissionLevel.SAFE, list_notes),
        ToolDefinition("read_note", "ler nota local", PermissionLevel.SAFE, read_note),
        ToolDefinition("create_reminder", "criar lembrete simples", PermissionLevel.MEDIUM, create_reminder),
        ToolDefinition("create_event", "criar evento na agenda local", PermissionLevel.MEDIUM, create_event),
        ToolDefinition("list_events", "listar agenda local", PermissionLevel.SAFE, list_events),
        ToolDefinition("export_history", "exportar histórico da conversa", PermissionLevel.MEDIUM, export_history),
        ToolDefinition("memory_list", "listar memória do usuário", PermissionLevel.SAFE, memory_list),
        ToolDefinition("memory_add", "adicionar memória", PermissionLevel.MEDIUM, memory_add),
        ToolDefinition("memory_search", "buscar na memória", PermissionLevel.SAFE, memory_search),
        ToolDefinition("memory_forget", "esquecer item da memória", PermissionLevel.HIGH, memory_forget),
        ToolDefinition("browser_click", "clicar botão ou link por texto", PermissionLevel.MEDIUM, browser_click),
        ToolDefinition("browser_fill", "preencher campo de formulário", PermissionLevel.MEDIUM, browser_fill),
        ToolDefinition("analyze_project", "analisar estrutura do projeto atual", PermissionLevel.SAFE, analyze_project),
    ]
    for tool in tools:
        registry.register(tool)
    return registry
