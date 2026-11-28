"""
Generic Action Models for CHAOS-INTEL (Person 2).
Provides generic TestAction and ChaosAction contracts so upstream platform never deals with tool specifics.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from packages.schemas.python.models import FaultType, RollbackStrategy, Severity


class TestAction(BaseModel):
    __test__ = False
    step_id: str = Field(default_factory=lambda: f"step_{uuid4().hex[:8]}")
    action_type: str  # e.g., "HTTP_REQUEST", "BROWSER_NAVIGATE", "BROWSER_CLICK", "ASSERT_STATUS"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    expected_outcome: Optional[str] = None
    timeout_ms: int = Field(default=10000, ge=100)


class ChaosAction(BaseModel):
    action_id: str = Field(default_factory=lambda: f"chaos_{uuid4().hex[:8]}")
    target_identifier: str  # Container name, service hostname, or pod
    fault_type: FaultType
    parameters: Dict[str, Any] = Field(default_factory=dict)
    duration_seconds: int = Field(default=30, ge=5, le=600)
    blast_radius_percent: int = Field(default=33, ge=1, le=100)
    environment: str = "local"
    rollback_strategy: RollbackStrategy = RollbackStrategy.AUTO_WATCHDOG
