"""
Safety Guardrails & Blast Radius Enforcement for CHAOS-INTEL (Person 2).
Guarantees experiments never target production, exceed duration limits, or execute raw shell strings.
"""

from __future__ import annotations
import re
from typing import Set, Tuple
from services.testing_agents.common.actions import ChaosAction


ALLOWED_ENVIRONMENTS: Set[str] = {"local", "test", "staging", "dev"}
FORBIDDEN_TARGET_PATTERNS = [
    re.compile(r"prod(uction)?", re.IGNORECASE),
    re.compile(r"aws|gcp|azure\.com", re.IGNORECASE),
    re.compile(r"^(10\.|172\.(1[6-9]|2[0-9]|3[01])\.|192\.168\.)"),  # Production subnets if configured
]
MAX_DURATION_SECONDS = 300  # 5 minutes absolute cap
MAX_BLAST_RADIUS_PERCENT = 50  # Max 50% of container replicas


class SafetyValidationError(Exception):
    pass


class SafetyValidator:
    """Validates chaos actions before queueing or execution."""

    def validate(self, action: ChaosAction) -> Tuple[bool, str]:
        # 1. Environment Guard
        env = action.environment.lower().strip()
        if env not in ALLOWED_ENVIRONMENTS:
            return False, f"Safety violation: Target environment '{env}' is not allowed. Only {ALLOWED_ENVIRONMENTS} permitted."

        # 2. Target Name & Production Pattern Check
        target = action.target_identifier.lower().strip()
        for pattern in FORBIDDEN_TARGET_PATTERNS:
            if pattern.search(target):
                return False, f"Safety violation: Target '{target}' matches forbidden production pattern."

        # 3. Maximum Duration Check
        if action.duration_seconds > MAX_DURATION_SECONDS:
            return False, f"Safety violation: Duration {action.duration_seconds}s exceeds platform limit of {MAX_DURATION_SECONDS}s."

        # 4. Blast Radius Check
        if action.blast_radius_percent > MAX_BLAST_RADIUS_PERCENT:
            return False, f"Safety violation: Blast radius {action.blast_radius_percent}% exceeds safe ceiling of {MAX_BLAST_RADIUS_PERCENT}%."

        # 5. Shell Command Injection Check in Parameters
        for key, val in action.parameters.items():
            if isinstance(val, str):
                if any(char in val for char in [";", "&&", "||", "`", "$("]):
                    return False, f"Safety violation: Dangerous shell metacharacters detected in parameter '{key}'."

        return True, "Safety validation passed."
