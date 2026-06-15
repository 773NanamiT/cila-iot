"""
Resolution Module - Unified conflict resolution strategies for CILA-IoT.

This module provides integrated resolution approaches for:
  - Combined Resolution: Unified multi-method conflict resolution
  - General Resolution: Standard resolution for common conflicts
"""

from .combined import suggest_combined_resolution
from .general import suggest_general_resolution

__all__ = [
    # Combined Resolution
    'suggest_combined_resolution',
    
    # General Resolution
    'suggest_general_resolution',
]
