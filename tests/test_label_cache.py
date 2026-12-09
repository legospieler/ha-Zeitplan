from unittest.mock import patch

from custom_components.zeitplan import _get_cached_label_data, _invalidate_label_cache


def test_label_data_is_built_once_until_invalidated():
    cache = {"value": None}
    expected = ([{"label_id": "garden", "name": "Garden"}], {"light.patio": ["garden"]})

    with patch("custom_components.zeitplan._build_label_data", return_value=expected) as build:
        assert _get_cached_label_data(None, cache) == expected
        assert _get_cached_label_data(None, cache) == expected
        build.assert_called_once_with(None)

        _invalidate_label_cache(cache)
        assert _get_cached_label_data(None, cache) == expected
        assert build.call_count == 2
