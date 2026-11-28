"""
Closed-loop feedback engine for CHAOS-INTEL (Person 1).
Integrates historical test and chaos run outcomes to adaptively optimize risk scoring and candidate prioritization.
"""

from .feedback_loop import ClosedLoopFeedbackEngine, FeedbackAdjustment

__all__ = ["ClosedLoopFeedbackEngine", "FeedbackAdjustment"]
