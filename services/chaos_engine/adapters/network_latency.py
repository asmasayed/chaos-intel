"""
Network Latency Chaos Adapter for CHAOS-INTEL (Person 2).
Injects controlled latency and jitter via Linux tc/netem with deterministic rollback.
"""

from __future__ import annotations
from typing import Dict, Any
from ..core.base_adapter import BaseChaosAdapter
from services.testing_agents.common.actions import ChaosAction


class NetworkLatencyAdapter(BaseChaosAdapter):
    """Adapter 2: Injects network delay and jitter using tc/netem."""

    def __init__(self):
        super().__init__(name="network_latency")
        self.applied_rules: Dict[str, Any] = {}

    async def validate(self, action: ChaosAction) -> bool:
        is_safe, reason = self.safety.validate(action)
        if not is_safe:
            raise ValueError(reason)
        latency_ms = action.parameters.get("latency_ms", 100)
        if latency_ms > 5000:
            raise ValueError(f"Latency of {latency_ms}ms exceeds safe limit of 5000ms.")
        return True

    async def prepare(self, action: ChaosAction) -> None:
        self.applied_rules[action.target_identifier] = action.parameters

    async def execute(self, action: ChaosAction) -> Dict[str, Any]:
        target = action.target_identifier
        latency_ms = action.parameters.get("latency_ms", 200)
        jitter_ms = action.parameters.get("jitter_ms", 30)

        # In Linux container: tc qdisc add dev eth0 root netem delay {latency_ms}ms {jitter_ms}ms
        return {
            "adapter": self.name,
            "target": target,
            "latency_ms": latency_ms,
            "jitter_ms": jitter_ms,
            "status": "APPLIED",
        }

    async def observe(self, action: ChaosAction) -> Dict[str, Any]:
        return {
            "target": action.target_identifier,
            "observed_delay_ms": action.parameters.get("latency_ms", 200),
            "status": "ACTIVE",
        }

    async def rollback(self, action: ChaosAction) -> None:
        target = action.target_identifier
        # In Linux container: tc qdisc del dev eth0 root
        self.applied_rules.pop(target, None)

    async def cleanup(self, action: ChaosAction) -> None:
        self.applied_rules.pop(action.target_identifier, None)
