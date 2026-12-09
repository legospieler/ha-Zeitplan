"""Behavior tests for the label registry snapshot and cache invalidation.

The production helpers are loaded from __init__.py without importing Home Assistant.
Registry APIs are represented by mutable fakes so each test exercises the real
snapshot-building and cache code against registry changes.
"""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from types import SimpleNamespace


ROOT = Path(__file__).parents[1] / "custom_components" / "zeitplan" / "__init__.py"


class FakeRegistry:
    def __init__(self, values):
        self.values = values


class FakeHass:
    def __init__(self):
        self.config_entries = SimpleNamespace(
            async_entries=lambda: [SimpleNamespace(entry_id="entry-1")]
        )
        self.states = SimpleNamespace(get=lambda entity_id: object() if entity_id in self.active else None)
        self.active = set()


class LabelCacheBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ast.parse(ROOT.read_text(encoding="utf-8"))
        wanted = {"_build_label_data", "_get_cached_label_data", "_invalidate_label_cache", "_register_label_cache_listeners"}
        functions = [
            node for node in source.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in wanted
        ]
        if {node.name for node in functions} != wanted:
            raise AssertionError("Could not locate all production label-cache helpers")
        module = ast.Module(
            body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *functions],
            type_ignores=[],
        )
        code = compile(module, str(ROOT), "exec")
        cls.namespace = {
            "Any": object,
            "HomeAssistant": object,
        }
        exec(code, cls.namespace)

    def setUp(self):
        self.hass = FakeHass()
        self.label_registry = SimpleNamespace(labels={
            "label-1": SimpleNamespace(label_id="label-1", name="Testlabel")
        })
        self.area_registry = SimpleNamespace(areas={
            "area-1": SimpleNamespace(id="area-1", labels=set())
        })
        self.device_registry = SimpleNamespace(devices=[])
        self.entity_registry = SimpleNamespace(entities={})
        self.device_entries = []

        def registry_getter(registry):
            return lambda _hass: registry

        def devices_for_entry(registry, entry_id):
            return [item for item in registry.devices if entry_id in item.config_entries]

        self.namespace = dict(self.namespace_base)
        self.namespace.update({
            "label_registry": SimpleNamespace(async_get=registry_getter(self.label_registry),
                EVENT_LABEL_REGISTRY_UPDATED="label_registry_updated"),
            "area_registry": SimpleNamespace(async_get=registry_getter(self.area_registry),
                EVENT_AREA_REGISTRY_UPDATED="area_registry_updated"),
            "device_registry": SimpleNamespace(async_get=registry_getter(self.device_registry),
                async_entries_for_config_entry=devices_for_entry,
                EVENT_DEVICE_REGISTRY_UPDATED="device_registry_updated"),
            "entity_registry": SimpleNamespace(async_get=registry_getter(self.entity_registry),
                EVENT_ENTITY_REGISTRY_UPDATED="entity_registry_updated"),
        })
        # Re-execute the exact production helper definitions with this test's
        # mutable registry objects bound to their Home Assistant API names.
        source = ast.parse(ROOT.read_text(encoding="utf-8"))
        wanted = {"_build_label_data", "_get_cached_label_data", "_invalidate_label_cache", "_register_label_cache_listeners"}
        functions = [node for node in source.body if isinstance(node, ast.FunctionDef) and node.name in wanted]
        module = ast.Module(
            body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *functions],
            type_ignores=[],
        )
        exec(compile(module, str(ROOT), "exec"), self.namespace)
        self.cache = {"value": None}

    @property
    def namespace_base(self):
        return self.__class__.namespace

    def add_entity(self, entity_id, *, labels=(), device_id=None, area_id=None):
        self.entity_registry.entities[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            labels=set(labels),
            device_id=device_id,
            area_id=area_id,
        )
        self.hass.active.add(entity_id)

    def add_device(self, device_id, *, labels=(), area_id=None):
        device = SimpleNamespace(
            id=device_id,
            labels=set(labels),
            area_id=area_id,
            config_entries={"entry-1"},
        )
        self.device_registry.devices.append(device)
        return device

    def cached_labels(self):
        return self.namespace["_get_cached_label_data"](self.hass, self.cache)[1]

    def invalidate(self):
        self.namespace["_invalidate_label_cache"](self.cache)

    def test_adding_and_removing_entity_label_rebuilds_snapshot(self):
        self.add_entity("light.kitchen")
        self.assertNotIn("light.kitchen", self.cached_labels())

        self.entity_registry.entities["light.kitchen"].labels.add("label-1")
        self.invalidate()
        self.assertEqual(self.cached_labels()["light.kitchen"], ["label-1"])

        self.entity_registry.entities["light.kitchen"].labels.remove("label-1")
        self.invalidate()
        self.assertNotIn("light.kitchen", self.cached_labels())

    def test_new_entity_assigned_to_label_is_included_after_invalidation(self):
        self.add_entity("light.first", labels={"label-1"})
        self.assertEqual(set(self.cached_labels()), {"light.first"})

        self.add_entity("switch.second", labels={"label-1"})
        self.invalidate()
        self.assertEqual(set(self.cached_labels()), {"light.first", "switch.second"})

    def test_removing_entity_from_registry_removes_it_from_snapshot(self):
        self.add_entity("light.kitchen", labels={"label-1"})
        self.assertIn("light.kitchen", self.cached_labels())

        del self.entity_registry.entities["light.kitchen"]
        self.hass.active.discard("light.kitchen")
        self.invalidate()
        self.assertNotIn("light.kitchen", self.cached_labels())

    def test_device_label_addition_and_removal_updates_all_linked_entities(self):
        device = self.add_device("device-1")
        self.add_entity("light.kitchen", device_id=device.id)
        self.add_entity("sensor.temperature", device_id=device.id)

        self.assertEqual(self.cached_labels(), {})
        device.labels.add("label-1")
        self.invalidate()
        self.assertEqual(self.cached_labels(), {
            "light.kitchen": ["label-1"],
            "sensor.temperature": ["label-1"],
        })

        device.labels.remove("label-1")
        self.invalidate()
        self.assertEqual(self.cached_labels(), {})

    def test_area_label_addition_and_removal_updates_entities_in_area(self):
        self.add_entity("light.kitchen", area_id="area-1")
        self.add_entity("switch.kitchen", area_id="area-1")

        self.assertEqual(self.cached_labels(), {})
        self.area_registry.areas["area-1"].labels.add("label-1")
        self.invalidate()
        self.assertEqual(self.cached_labels(), {
            "light.kitchen": ["label-1"],
            "switch.kitchen": ["label-1"],
        })

        self.area_registry.areas["area-1"].labels.remove("label-1")
        self.invalidate()
        self.assertEqual(self.cached_labels(), {})

    def test_device_area_label_is_inherited_when_entity_has_no_area(self):
        device = self.add_device("device-1", area_id="area-1")
        self.area_registry.areas["area-1"].labels.add("label-1")
        self.add_entity("sensor.temperature", device_id=device.id)

        self.assertEqual(self.cached_labels(), {
            "sensor.temperature": ["label-1"],
        })

    def test_snapshot_is_reused_until_invalidated(self):
        self.add_entity("light.kitchen", labels={"label-1"})
        first = self.cached_labels()
        self.entity_registry.entities["light.kitchen"].labels.clear()

        self.assertIs(self.cached_labels(), first)
        self.invalidate()
        self.assertNotIn("light.kitchen", self.cached_labels())


if __name__ == "__main__":
    unittest.main()
