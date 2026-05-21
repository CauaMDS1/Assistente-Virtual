import unittest

from jarvis.tools.permissions import PermissionLevel
from jarvis.tools.registry import ToolDefinition, ToolRegistry


class ToolRegistryTest(unittest.TestCase):
    def test_safe_tool_executes_immediately(self):
        registry = ToolRegistry()
        registry.register(
            ToolDefinition(
                "hello",
                "dizer olá",
                PermissionLevel.SAFE,
                lambda args: f"olá {args['name']}",
            )
        )

        self.assertEqual(registry.execute("hello", {"name": "Jarvis"}), "olá Jarvis")

    def test_high_tool_requires_confirmation(self):
        registry = ToolRegistry()
        calls = []
        registry.register(
            ToolDefinition(
                "danger",
                "ação sensível",
                PermissionLevel.HIGH,
                lambda args: calls.append("done") or "feito",
            )
        )

        response = registry.execute("danger", {})
        self.assertIn("precisa de confirmação", response)
        self.assertEqual(calls, [])
        self.assertEqual(registry.confirm_pending(), "feito")
        self.assertEqual(calls, ["done"])


if __name__ == "__main__":
    unittest.main()
