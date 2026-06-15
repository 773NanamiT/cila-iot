"""Aggregation module for combining and summarizing evaluation results."""

from .aggregator_logic import main as run_aggregator_logic
from .aggregator_methods import find_latest_base, run_aggregate

__all__ = [
    "run_aggregator_logic",
    "find_latest_base",
    "run_aggregate",
]
