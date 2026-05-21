"""Permissões por ação para ferramentas do Jarvis."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Optional


class PermissionLevel(str, Enum):
    SAFE = "segura"
    MEDIUM = "media"
    HIGH = "alta"
    CRITICAL = "critica"


@dataclass
class PendingAction:
    tool_name: str
    description: str
    execute: Callable[[], str]
    permission: PermissionLevel
    args: dict[str, Any]


class PermissionManager:
    """Decide se uma ferramenta pode rodar imediatamente ou precisa confirmação."""

    def __init__(self):
        self.pending: Optional[PendingAction] = None

    def run_or_request(
        self,
        *,
        tool_name: str,
        description: str,
        permission: PermissionLevel,
        args: dict[str, Any],
        execute: Callable[[], str],
    ) -> tuple[bool, str]:
        if permission in (PermissionLevel.SAFE, PermissionLevel.MEDIUM):
            return True, execute()

        self.pending = PendingAction(
            tool_name=tool_name,
            description=description,
            execute=execute,
            permission=permission,
            args=args,
        )
        nivel = "crítica" if permission == PermissionLevel.CRITICAL else "sensível"
        return False, (
            f"A ação {nivel} '{description}' precisa de confirmação. "
            "Diga confirmar ação para executar ou cancelar ação para descartar."
        )

    def confirm(self) -> str:
        if not self.pending:
            return "Não há ação pendente para confirmar."
        pending = self.pending
        self.pending = None
        return pending.execute()

    def cancel(self) -> str:
        if not self.pending:
            return "Não há ação pendente para cancelar."
        description = self.pending.description
        self.pending = None
        return f"Ação cancelada: {description}."
