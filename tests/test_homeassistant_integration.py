"""Home Assistant Core integration tests for Zeitplan security boundaries."""

from unittest.mock import patch

import pytest

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.zeitplan import DOMAIN
from custom_components.zeitplan.access_control import normalize_access_control
from custom_components.zeitplan.security import async_execute_as_creator


@pytest.fixture
async def zeitplan_entry(hass):
    """Load Zeitplan into a real Home Assistant test instance."""
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "websocket_api", {})
    assert await async_setup_component(hass, "frontend", {})

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={},
        title="Zeitplan security integration test",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    yield entry
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _access_token(hass, user):
    """Create a real Home Assistant access token for a test user."""
    refresh_token = await hass.auth.async_create_refresh_token(
        user, "zeitplan-integration-tests"
    )
    return hass.auth.async_create_access_token(refresh_token)


async def test_upcoming_websocket_denies_user_without_view_permission(
    hass, zeitplan_entry, hass_ws_client
):
    """A real authenticated non-admin WebSocket user cannot call upcoming without view."""
    user = await hass.auth.async_create_user("Toggle only")
    token = await _access_token(hass, user)

    data = hass.data[DOMAIN][zeitplan_entry.entry_id]
    data["roles_enabled"] = True
    data["access_control"] = normalize_access_control(
        {
            "groups": [{"id": "g1", "name": "Allowed"}],
            "roles": [
                {
                    "id": "toggle-only",
                    "name": "Toggle only",
                    "groups": ["g1"],
                    "floors": ["__none__"],
                    "areas": ["__none__"],
                    "types": ["light"],
                    "permissions": {"view": False, "toggle": True},
                }
            ],
            "users": {user.id: {"roles": ["toggle-only"]}},
        }
    )

    client = await hass_ws_client(hass, token)
    await client.send_json(
        {"id": 41, "type": "zeitplan/upcoming", "days": 14}
    )
    response = await client.receive_json()

    assert response["id"] == 41
    assert response["success"] is False
    assert response["error"]["code"] == "not_authorized"


async def test_scheduled_service_runs_through_ha_with_creator_context(
    hass, hass_admin_user
):
    """The registered HA service receives the actual creator Context."""
    hass.states.async_set("light.test_lamp", "off")
    calls = []

    async def capture_service(call):
        calls.append(
            {
                "user_id": call.context.user_id,
                "parent_id": call.context.parent_id,
                "data": dict(call.data),
            }
        )

    hass.services.async_register("zeitplan_test", "capture", capture_service)

    executed, reason = await async_execute_as_creator(
        hass,
        {"created_by": hass_admin_user.id},
        "light.test_lamp",
        "zeitplan_test",
        "capture",
        {"entity_id": "light.test_lamp", "value": "on"},
        Context,
        POLICY_CONTROL,
    )
    await hass.async_block_till_done()

    assert executed is True
    assert reason is None
    assert len(calls) == 1
    assert calls[0]["user_id"] == hass_admin_user.id
    assert calls[0]["data"]["entity_id"] == "light.test_lamp"
    assert calls[0]["data"]["value"] == "on"


async def test_revoked_ha_control_permission_prevents_real_service_call(hass, local_auth):
    """A real HA user with a denied entity policy cannot invoke the service."""
    user = await hass.auth.async_create_user("Restricted creator")
    hass.states.async_set("light.private_lamp", "off")
    calls = []

    async def capture_service(call):
        calls.append(call)

    hass.services.async_register("zeitplan_test", "restricted", capture_service)

    with patch.object(user.permissions, "check_entity", return_value=False):
        executed, reason = await async_execute_as_creator(
            hass,
            {"created_by": user.id},
            "light.private_lamp",
            "zeitplan_test",
            "restricted",
            {"entity_id": "light.private_lamp"},
            Context,
            POLICY_CONTROL,
        )

    await hass.async_block_till_done()
    assert executed is False
    assert "Steuerrecht" in reason
    assert calls == []


async def test_missing_creator_never_calls_home_assistant_service(hass):
    """Legacy schedules without creator metadata fail closed in Home Assistant."""
    calls = []

    async def capture_service(call):
        calls.append(call)

    hass.services.async_register("zeitplan_test", "legacy", capture_service)

    executed, reason = await async_execute_as_creator(
        hass,
        {},
        "light.legacy_lamp",
        "zeitplan_test",
        "legacy",
        {"entity_id": "light.legacy_lamp"},
        Context,
        POLICY_CONTROL,
    )

    await hass.async_block_till_done()
    assert executed is False
    assert "keinen gespeicherten Ersteller" in reason
    assert calls == []
