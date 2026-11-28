"""
Unit Tests for Person 2: Testing Agents & Chaos Engine.
Tests HTTP runner, WatchdogTimer, SafetyValidator, and Chaos Adapters.
"""

import pytest
import asyncio
from services.chaos_engine.safety.guardrails import SafetyValidator
from services.chaos_engine.lifecycle.watchdog import WatchdogTimer
from services.chaos_engine.adapters.container_kill import ContainerKillAdapter
from services.chaos_engine.adapters.network_latency import NetworkLatencyAdapter
from services.testing_agents.common.actions import ChaosAction, TestAction
from packages.schemas.python.models import FaultType


def test_safety_validator_enforces_blast_radius():
    validator = SafetyValidator()
    action = ChaosAction(
        target_identifier="db-replica",
        fault_type=FaultType.CONTAINER_KILL,
        environment="test",
        duration_seconds=60,
        blast_radius_percent=100,  # exceeds 50% limit
    )
    is_safe, reason = validator.validate(action)
    assert not is_safe
    assert "Blast radius" in reason


@pytest.mark.asyncio
async def test_watchdog_timer_fires_abort_callback():
    triggered = False

    async def on_rollback():
        nonlocal triggered
        triggered = True

    watchdog = WatchdogTimer(timeout_seconds=0.1, rollback_callback=on_rollback)
    watchdog.start()

    await asyncio.sleep(0.2)
    assert watchdog.is_triggered, "Watchdog must be triggered on timeout"
    assert triggered, "Watchdog must execute rollback callback on timeout"


@pytest.mark.asyncio
async def test_container_kill_lifecycle():
    adapter = ContainerKillAdapter()
    action = ChaosAction(
        target_identifier="simulated-container",
        fault_type=FaultType.CONTAINER_KILL,
        environment="local",
        duration_seconds=10,
        blast_radius_percent=20,
    )
    is_valid = await adapter.validate(action)
    assert is_valid is True

    await adapter.prepare(action)
    exec_res = await adapter.execute(action)
    assert exec_res["action_executed"] == "CONTAINER_STOPPED"

    obs_res = await adapter.observe(action)
    assert obs_res["observed_state"] == "DOWN"

    await adapter.rollback(action)
    await adapter.cleanup(action)


@pytest.mark.asyncio
async def test_network_latency_adapter_lifecycle():
    adapter = NetworkLatencyAdapter()
    action = ChaosAction(
        target_identifier="simulated-network",
        fault_type=FaultType.NETWORK_LATENCY,
        environment="local",
        duration_seconds=5,
        blast_radius_percent=25,
        parameters={"latency_ms": 200},
    )
    is_valid = await adapter.validate(action)
    assert is_valid is True

    await adapter.prepare(action)
    exec_res = await adapter.execute(action)
    assert exec_res["status"] == "APPLIED"

    obs_res = await adapter.observe(action)
    assert obs_res["status"] == "ACTIVE"

    await adapter.rollback(action)
    await adapter.cleanup(action)
