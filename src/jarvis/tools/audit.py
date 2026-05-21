"""Auditoria local das ações executadas pelo Jarvis."""

import json
import time
from typing import Any

from jarvis.config.settings import AUDIT_FILE


class AuditLogger:
    def __init__(self, path=AUDIT_FILE):
        self.path = path

    def record(
        self,
        *,
        tool: str,
        permission: str,
        args: dict[str, Any],
        result: str,
        confirmed: bool,
    ) -> None:
        item = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "tool": tool,
            "permission": permission,
            "args": args,
            "result": result[:1000],
            "confirmed": confirmed,
        }
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        except OSError:
            pass
