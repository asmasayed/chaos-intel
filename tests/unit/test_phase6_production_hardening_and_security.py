"""
Unit & Security Tests for Phase 6: Production Hardening, Secret Sanitization & DoD Verification.
"""

import pytest
from packages.schemas.python.models import FaultType
from services.testing_agents.api.client import sanitize_secrets
from services.chaos_engine.safety.guardrails import SafetyValidator
from services.testing_agents.common.actions import ChaosAction


def test_secret_scrubbing_bearer_tokens_and_passwords():
    """Validates that sensitive credentials, bearer tokens and passwords are redacted."""
    raw_header = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.secretpayload"
    sanitized = sanitize_secrets(raw_header)
    assert "[REDACTED]" in sanitized
    assert "secretpayload" not in sanitized

    raw_query = "https://api.external.com/v1/data?api_key=sk_live_123456789&user=alice"
    sanitized_query = sanitize_secrets(raw_query)
    assert "api_key=[REDACTED]" in sanitized_query
    assert "sk_live_123456789" not in sanitized_query

    raw_json = '{"token": "xyz987token", "password": "SuperSecretPassword123"}'
    sanitized_json = sanitize_secrets(raw_json)
    assert "SuperSecretPassword123" not in sanitized_json
    assert "[REDACTED]" in sanitized_json


def test_safety_validator_rejects_production_targets_and_subnets():
    """Validates that SafetyValidator blocks any attempt to target production environments or production hostnames."""
    validator = SafetyValidator()

    # 1. Environment Guard
    action_prod_env = ChaosAction(
        fault_type=FaultType.CONTAINER_KILL,
        target_identifier="local-svc",
        environment="production",
        duration_seconds=30,
        blast_radius_percent=25,
    )
    passed, msg = validator.validate(action_prod_env)
    assert not passed
    assert "environment" in msg.lower()

    # 2. Production Hostname Pattern
    action_prod_target = ChaosAction(
        fault_type=FaultType.CONTAINER_KILL,
        target_identifier="production-payments-db",
        environment="test",
        duration_seconds=30,
        blast_radius_percent=25,
    )
    passed, msg = validator.validate(action_prod_target)
    assert not passed
    assert "production pattern" in msg.lower()

    # 3. AWS / Cloud Domain
    action_cloud = ChaosAction(
        fault_type=FaultType.CONTAINER_KILL,
        target_identifier="rds.us-east-1.amazonaws.com",
        environment="staging",
        duration_seconds=30,
        blast_radius_percent=25,
    )
    passed, msg = validator.validate(action_cloud)
    assert not passed
    assert "production pattern" in msg.lower()


def test_safety_validator_rejects_shell_metacharacters():
    """Validates that command injection attempts via parameters are blocked."""
    validator = SafetyValidator()

    dangerous_action = ChaosAction(
        fault_type=FaultType.NETWORK_LATENCY,
        target_identifier="dev-service",
        environment="local",
        duration_seconds=30,
        blast_radius_percent=25,
        parameters={"delay_ms": "300; rm -rf /"},
    )
    passed, msg = validator.validate(dangerous_action)
    assert not passed
    assert "shell metacharacters" in msg.lower()


def test_safety_validator_rejects_oversized_blast_radius_and_duration():
    """Validates blast radius <= 50% and duration <= 300s caps."""
    validator = SafetyValidator()

    excessive_radius = ChaosAction(
        fault_type=FaultType.CONTAINER_KILL,
        target_identifier="dev-service",
        environment="local",
        duration_seconds=30,
        blast_radius_percent=75,
    )
    passed, msg = validator.validate(excessive_radius)
    assert not passed
    assert "blast radius" in msg.lower()

    excessive_duration = ChaosAction(
        fault_type=FaultType.CONTAINER_KILL,
        target_identifier="dev-service",
        environment="local",
        duration_seconds=400,
        blast_radius_percent=25,
    )
    passed, msg = validator.validate(excessive_duration)
    assert not passed
    assert "duration" in msg.lower()
