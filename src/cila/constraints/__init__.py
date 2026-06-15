"""
Constraints Module - Unified constraint handling for CILA-IoT.

This module provides integrated constraint management for:
  - Common Utilities: Shared tools for constraint processing
  - Consistency Constraints: Configuration consistency enforcement
  - Hard Constraints: Critical hardware and network constraints
  - Soft Constraints: Preference-based optimization constraints
"""

from . import common
from . import consistency
from . import hard
from . import soft

__all__ = [
    'common',
    'consistency',
    'hard',
    'soft',
]
