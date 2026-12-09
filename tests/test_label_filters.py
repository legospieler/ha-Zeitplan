from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from custom_components.zeitplan import _label_data


class LabelDataTests(TestCase):
    def test_label_data_combines_entity_device_and_area_labels(self):
        label_registry = SimpleNamespace(
            labels={
                "label_entity": SimpleNamespace(label_id="label_entity", name="Entity"),
                "label_device": SimpleNamespace(label_id="label_device", name="Device"),
                "label_area": SimpleNamespace(label_id="label_area", name="Area"),
            }
        )
        area_registry = SimpleNamespace(
            areas={
                "area_1": SimpleNamespace(id="area_1", labels={"label_area"}),
            }
        )
        device_registry = SimpleNamespace(
            devices={
                "device_1": SimpleNamespace(id="device_1", area_id="area_1", labels={"label_device"}),
            }
        )
        entity_registry = SimpleNamespace(
            entities={
                "light.test": SimpleNamespace(
                    entity_id="light.test",
                    labels={"label_entity"},
                    device_id="device_1",
                    area_id=None,
                ),
                "sensor.direct_area": SimpleNamespace(
                    entity_id="sensor.direct_area",
                    labels=set(),
                    device_id=None,
                    area_id="area_1",
                ),
                "sensor.unlabeled": SimpleNamespace(
                    entity_id="sensor.unlabeled",
                    labels=set(),
                    device_id=None,
                    area_id=None,
                ),
            }
        )

        with (
            patch("custom_components.zeitplan.label_registry.async_get", return_value=label_registry),
            patch("custom_components.zeitplan.area_registry.async_get", return_value=area_registry),
            patch("custom_components.zeitplan.device_registry.async_get", return_value=device_registry),
            patch("custom_components.zeitplan.entity_registry.async_get", return_value=entity_registry),
        ):
            labels, entity_labels = _label_data(None)

        self.assertEqual(
            [item["label_id"] for item in labels],
            ["label_area", "label_device", "label_entity"],
        )
        self.assertEqual(
            entity_labels,
            {
                "light.test": ["label_area", "label_device", "label_entity"],
                "sensor.direct_area": ["label_area"],
            },
        )
