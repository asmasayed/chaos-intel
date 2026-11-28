"""
Timeout Watchdog for CHAOS-INTEL (Person 2).
Ensures an automated rollback is executed if the worker process hangs or crashes during a chaos injection.
"""

from __future__ import annotations
import asyncio
from typing import Callable, Coroutine, Any, Optional
import logging

logger = logging.getLogger("chaos.watchdog")


class WatchdogTimer:
    """Executes a rollback callback if not cancelled before expiration."""

    def __init__(self, timeout_seconds: float, rollback_callback: Callable[[], Coroutine[Any, Any, None]]):
        self.timeout_seconds = timeout_seconds
        self.rollback_callback = rollback_callback
        self.task: Optional[asyncio.Task] = None
        self.is_triggered = False

    def start(self) -> None:
        """Start the watchdog countdown."""
        self.task = asyncio.create_task(self._countdown())

    async def _countdown(self) -> None:
        try:
            await asyncio.sleep(self.timeout_seconds)
            logger.warning(f"WATCHDOG EXPIRED after {self.timeout_seconds}s! Triggering emergency rollback...")
            self.is_triggered = True
            await self.rollback_callback()
        except asyncio.CancelledError:
            # Watchdog was cancelled cleanly by normal completion
            pass

    def cancel(self) -> None:
        """Cancel watchdog upon successful normal experiment completion."""
        if self.task and not self.task.done():
            self.task.cancel()
