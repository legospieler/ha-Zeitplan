"""Shared execution dispatcher for ZeitPlan automations.

The dispatcher owns the common execution gate. Trigger providers only submit
an automation/trigger identifier; condition and action behavior is supplied by
handlers so the dispatcher itself never calls Home Assistant services.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Awaitable, Callable


@dataclass(frozen=True, slots=True)
class DispatchResult:
    """Outcome of one dispatcher request."""

    automation_id: str
    trigger_id: str
    status: str
    message: str = ""


class AutomationDispatcher:
    """Serialize automation runs and apply common pre-execution checks."""

    def __init__(
        self,
        *,
        resolve_automation: Callable[[str], Any | None],
        evaluate_conditions: Callable[[Any, datetime], Awaitable[tuple[bool, str]]],
        execute_actions: Callable[[Any, str, datetime, dict[str, Any]], Awaitable[bool | None]],
        log: Callable[[str, str, str, datetime], Awaitable[None]],
        max_concurrent: int = 1,
    ) -> None:
        if type(max_concurrent) is not int or max_concurrent < 1:
            raise ValueError("max_concurrent must be a positive integer")
        self._resolve_automation = resolve_automation
        self._evaluate_conditions = evaluate_conditions
        self._execute_actions = execute_actions
        self._log = log
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._active: set[str] = set()
        self._stopped = False

    @property
    def active_automation_ids(self) -> frozenset[str]:
        """Return a read-only snapshot of automation IDs currently queued/running."""
        return frozenset(self._active)

    @property
    def stopped(self) -> bool:
        return self._stopped

    async def async_dispatch(
        self,
        automation_id: str,
        trigger_id: str,
        triggered_at: datetime,
        payload: dict[str, Any] | None = None,
    ) -> DispatchResult:
        """Dispatch one trigger while preventing overlapping runs of the same automation."""
        if self._stopped:
            return DispatchResult(automation_id, trigger_id, "stopped", "Dispatcher stopped")
        if not isinstance(automation_id, str) or not automation_id:
            raise ValueError("automation_id is required")
        if not isinstance(trigger_id, str) or not trigger_id:
            raise ValueError("trigger_id is required")
        if not isinstance(triggered_at, datetime):
            raise TypeError("triggered_at must be a datetime")

        if automation_id in self._active:
            await self._log(
                automation_id,
                "skipped",
                "Duplicate trigger ignored while this automation is queued or running",
                triggered_at,
            )
            return DispatchResult(
                automation_id, trigger_id, "skipped", "Automation is already active"
            )

        self._active.add(automation_id)
        try:
            async with self._semaphore:
                if self._stopped:
                    return DispatchResult(
                        automation_id, trigger_id, "stopped", "Dispatcher stopped"
                    )

                automation = self._resolve_automation(automation_id)
                if automation is None:
                    message = "Automation no longer exists"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)

                if not automation.enabled:
                    message = "Automation is disabled"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)

                trigger = next(
                    (item for item in automation.triggers if item.id == trigger_id),
                    None,
                )
                if trigger is None:
                    message = "Trigger does not belong to this automation"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)

                conditions_match, reason = await self._evaluate_conditions(
                    automation, triggered_at
                )
                if not conditions_match:
                    message = f"Condition not met: {reason}"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)

                # Condition evaluation may await HA state/calendar I/O. Resolve a
                # fresh snapshot afterwards and only execute if the definition is
                # still byte-for-byte equivalent at the model level to the one
                # whose conditions were checked. This prevents a save/delete
                # during evaluation from running unchecked actions.
                latest_automation = self._resolve_automation(automation_id)
                if latest_automation is None:
                    message = "Automation was deleted while conditions were evaluated"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)
                if latest_automation != automation:
                    message = "Automation changed while conditions were evaluated"
                    await self._log(automation_id, "skipped", message, triggered_at)
                    return DispatchResult(automation_id, trigger_id, "skipped", message)

                executed = await self._execute_actions(
                    latest_automation, trigger_id, triggered_at, dict(payload or {})
                )
                if executed is False:
                    return DispatchResult(
                        automation_id, trigger_id, "skipped", "No action was executed"
                    )
                return DispatchResult(automation_id, trigger_id, "executed")
        finally:
            self._active.discard(automation_id)

    def stop(self) -> None:
        """Reject new work and allow queued requests to leave without starting."""
        self._stopped = True
