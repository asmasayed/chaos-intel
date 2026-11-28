"""
Chaos Adapter Base Interface for CHAOS-INTEL (Person 2).
Enforces the mandatory 6-step lifecycle across all fault injection adapters:
validate() -> prepare() -> execute() -> observe() -> rollback() -> cleanup()
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Any
from ..safety.guardrails import SafetyValidator
from services.testing_agents.common.actions import ChaosAction


class BaseChaosAdapter(ABC):
    """Abstract base class for all localized chaos adapters."""

    def __init__(self, name: str):
        self.name = name
        self.safety = SafetyValidator()

    @abstractmethod
    async def validate(self, action: ChaosAction) -> bool:
        """Validate safety parameters, target existence, and environment boundaries."""
        pass

    @abstractmethod
    async def prepare(self, action: ChaosAction) -> None:
        """Prepare target or save pre-fault baseline configuration."""
        pass

    @abstractmethod
    async def execute(self, action: ChaosAction) -> Dict[str, Any]:
        """Inject the controlled failure."""
        pass

    @abstractmethod
    async def observe(self, action: ChaosAction) -> Dict[str, Any]:
        """Verify the fault is active and observe immediate impact."""
        pass

    @abstractmethod
    async def rollback(self, action: ChaosAction) -> None:
        """Undo the injected fault and restore target to normal state."""
        pass

    @abstractmethod
    async def cleanup(self, action: ChaosAction) -> None:
        """Remove temporary files, network rules, or resources created."""
        pass
