"""Registro de ferramentas executáveis pelo Jarvis."""

from dataclasses import dataclass
from typing import Any, Callable

from jarvis.tools.audit import AuditLogger
from jarvis.tools.permissions import PermissionLevel, PermissionManager


@dataclass
class ToolDefinition:
    name: str
    description: str
    permission: PermissionLevel
    handler: Callable[[dict[str, Any]], str]


class ToolRegistry:
    def __init__(self, audit: AuditLogger | None = None):
        self.audit = audit or AuditLogger()
        self.permissions = PermissionManager()
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition):
        self._tools[tool.name] = tool

    def names(self) -> list[str]:
        return sorted(self._tools)

    def describe_for_prompt(self) -> str:
        linhas = []
        for tool in sorted(self._tools.values(), key=lambda item: item.name):
            linhas.append(
                f"- {tool.name}: {tool.description}. Permissão: {tool.permission.value}"
            )
        return "\n".join(linhas)

    def execute(self, name: str, args: dict[str, Any] | None = None) -> str:
        args = args or {}
        tool = self._tools.get(name)
        if not tool:
            return f"Ferramenta desconhecida: {name}."

        def _run() -> str:
            result = tool.handler(args)
            self.audit.record(
                tool=tool.name,
                permission=tool.permission.value,
                args=args,
                result=result,
                confirmed=tool.permission in (PermissionLevel.HIGH, PermissionLevel.CRITICAL),
            )
            return result

        executed, message = self.permissions.run_or_request(
            tool_name=tool.name,
            description=tool.description,
            permission=tool.permission,
            args=args,
            execute=_run,
        )
        if not executed:
            self.audit.record(
                tool=tool.name,
                permission=tool.permission.value,
                args=args,
                result="aguardando confirmação",
                confirmed=False,
            )
        return message

    def confirm_pending(self) -> str:
        result = self.permissions.confirm()
        self.audit.record(
            tool="confirm_pending",
            permission="alta",
            args={},
            result=result,
            confirmed=True,
        )
        return result

    def cancel_pending(self) -> str:
        result = self.permissions.cancel()
        self.audit.record(
            tool="cancel_pending",
            permission="alta",
            args={},
            result=result,
            confirmed=False,
        )
        return result
