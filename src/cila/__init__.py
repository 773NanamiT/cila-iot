"""
CILA-IoT: Constraint-aware Intent-preserving LLM-based Adjustment Framework for IoT

A comprehensive framework for managing IoT device configurations with constraint reasoning,
intent preservation, and LLM-powered conflict resolution.

Main Modules:
    - agent: Multi-tier agent architecture for request processing and constraint reasoning
    - config: Central configuration and constants
    - constraints: Constraint detection and evaluation (hard, soft, consistency)
    - resolution: Conflict resolution strategies
    - types: Pydantic/Typed models and type definitions
    - utils: Utility functions and helpers
"""

from . import agent
from . import config
from . import constraints
from . import resolution
from . import types
from . import utils

__all__ = [
    'agent',
    'config',
    'constraints',
    'resolution',
    'types',
    'utils',
]
