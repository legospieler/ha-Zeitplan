"""WebSocket handler lifecycle tests."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest
from types import SimpleNamespace


INIT = Path(__file__).parents[1] / "custom_components" / "zeitplan" / "__init__.py"


class FakeWebsocketAPI:
    def __init__(self):
        self.registered = {}

    @staticmethod
    def websocket_command(schema):
        def decorate(handler):
            handler._ws_command = schema["type"]
            handler._ws_schema = schema
            return handler
        return decorate

    def async_register_command(self, hass, handler):
        self.registered[handler._ws_command] = handler


class FakeConnection:
    def __init__(self):
        self.errors = []

    def send_error(self, *args):
        self.errors.append(args)


def load_dispatcher():
    source = ast.parse(INIT.read_text(encoding="utf-8"))
    function = next(
        node for node in source.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_register_websocket_dispatchers"
    )
    module = ast.Module(
        body=[
            ast.ImportFrom(
                module="__future__",
                names=[ast.alias(name="annotations")],
                level=0,
            ),
            function,
        ],
        type_ignores=[],
    )
    ast.fix_missing_locations(module)
    api = FakeWebsocketAPI()
    namespace = {"DOMAIN": "zeitplan", "websocket_api": api}
    exec(compile(module, str(INIT), "exec"), namespace)
    return namespace["_register_websocket_dispatchers"], api


class WebsocketLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.register_dispatchers, self.api = load_dispatcher()
        self.hass = SimpleNamespace(data={"zeitplan": {}})
        self.schema = {"type": "zeitplan/list"}

    def make_handler(self, calls, label):
        def handler(_hass, _connection, _msg):
            calls.append(label)
        handler._ws_command = self.schema["type"]
        handler._ws_schema = self.schema
        return handler

    def test_dispatcher_resolves_current_handler_after_reload(self):
        calls = []
        first = self.make_handler(calls, "first")
        self.register_dispatchers(self.hass, {self.schema["type"]: first})
        self.assertEqual(len(self.api.registered), 1)

        self.hass.data["zeitplan"]["entry-1"] = {
            "websocket_active": True,
            "websocket_handlers": {self.schema["type"]: first},
        }
        connection = FakeConnection()
        self.api.registered[self.schema["type"]](
            self.hass, connection, {"id": 1}
        )
        self.assertEqual(calls, ["first"])

        second = self.make_handler(calls, "reloaded")
        self.hass.data["zeitplan"]["entry-1"]["websocket_handlers"] = {
            self.schema["type"]: second
        }
        self.api.registered[self.schema["type"]](
            self.hass, connection, {"id": 2}
        )
        self.assertEqual(calls, ["first", "reloaded"])
        self.assertEqual(len(self.api.registered), 1)

    def test_dispatcher_rejects_calls_while_entry_is_unloaded(self):
        calls = []
        handler = self.make_handler(calls, "should-not-run")
        self.register_dispatchers(self.hass, {self.schema["type"]: handler})
        self.hass.data["zeitplan"]["entry-1"] = {
            "websocket_active": False,
            "websocket_handlers": {self.schema["type"]: handler},
        }

        connection = FakeConnection()
        self.api.registered[self.schema["type"]](
            self.hass, connection, {"id": 7}
        )

        self.assertEqual(calls, [])
        self.assertEqual(len(connection.errors), 1)
        self.assertEqual(connection.errors[0][1], "not_loaded")


if __name__ == "__main__":
    unittest.main()
