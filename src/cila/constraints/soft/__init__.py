"""
Soft Constraint - Enforces preferential constraints for IoT optimization.

Implements soft constraint detection and evaluation for preference-based constraints.
"""

from . import detector
from . import evaluator
from .tool import evaluate_soft_constraints

__all__ = [
    'detector',
    'evaluator',
    'evaluate_soft_constraints',
]
