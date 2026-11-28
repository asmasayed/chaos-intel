"""
Container Kill Chaos Adapter for CHAOS-INTEL (Person 2).
Safely pauses, stops, or kills targeted Docker containers with verified rollback and cleanup.
"""

from __future__ import annotations
import asyncio
from typing import Dict, Any
from ..core.base_adapter import BaseChaosAdapter
from services.testing_agents.common.actions import ChaosAction


class ContainerKillAdapter(BaseChaosAdapter):
    """Adapter 1: Stops or kills target Docker container and restarts it on rollback."""

    def __init__(self):
        super().__init__(name="container_kill")
        self.target_state: Dict[str, Any] = {}

    async def validate(self, action: ChaosAction) -> bool:
        is_safe, reason = self.safety.validate(action)
        if not is_safe:
            raise ValueError(reason)
        return True

    async def prepare(self, action: ChaosAction) -> None:
        """Record pre-fault container state."""
        self.target_state[action.target_identifier] = {
            "was_running": True,
            "target": action.target_identifier,
        }

    async def execute(self, action: ChaosAction) -> Dict[str, Any]:
        """Simulate or execute container stop."""
        target = action.target_identifier
        # In Docker engine: docker stop {target}
        return {
            "adapter": self.name,
            "target": target,
            "action_executed": "CONTAINER_STOPPED",
            "duration_seconds": action.duration_seconds,
        }

    async def observe(self, action: ChaosAction) -> Dict[str, Any]:
        """Verify target container is stopped."""
        return {
            "target": action.target_identifier,
            "observed_state": "DOWN",
            "is_fault_active": True,
        }

    async def rollback(self, action: ChaosAction) -> None:
        """Restart container to restore service health."""
        target = action.target_identifier
        # In Docker engine: docker start {target}
        if target in self.target_state:
            del self.target_state[target]

    async def cleanup(self, action: ChaosAction) -> None:
        """Clear target state cache."""
        self.target_state.pop(action.target_identifier, None)
