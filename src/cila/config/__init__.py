"""
Configuration Module - Central configuration and constants for CILA-IoT.

This module provides:
  - Environment configuration (env.yaml)
  - Device configuration (devices.yaml)
  - State definitions (states.yaml)
  - Action catalog (action_catalog.yaml)
  - Conflict type definitions (conflict_types.yaml)
  - Runtime constants (constants.py)
  - Rule definitions (rules/)
"""

from .constants import (
  BASE_DIR,
  CONFIG_PATH,
  RULES_PATH,
  ENV_FILE,
  STATES_FILE,
  DEVICES_FILE,
  ACTION_CATALOG_FILE,
  SETTINGS_FILE,
  CONFLICT_TYPES_FILE,
  CRITICAL_RULES_FILE,
  FLEXIBLE_RULES_FILE,
  PROMPT_FLEX,
  PROMPT_CON,
  DEFAULT_PROMPT_FLEX_MODE,
  DEFAULT_PROMPT_CON_MODE,
)

# Backward-compatible aliases (old names used in docs/code)
CONFIG_DIR = CONFIG_PATH
ENV_CONFIG_PATH = ENV_FILE
STATES_CONFIG_PATH = STATES_FILE
DEVICES_CONFIG_PATH = DEVICES_FILE
ACTION_CATALOG_PATH = ACTION_CATALOG_FILE
CONFLICT_TYPES_PATH = CONFLICT_TYPES_FILE

__all__ = [
  # Core paths
  'BASE_DIR',
  'CONFIG_PATH',
  'RULES_PATH',
  'ENV_FILE',
  'STATES_FILE',
  'DEVICES_FILE',
  'SETTINGS_FILE',
  'CONFLICT_TYPES_FILE',
  'CRITICAL_RULES_FILE',
  'FLEXIBLE_RULES_FILE',
  # Aliases
  'CONFIG_DIR',
  'ENV_CONFIG_PATH',
  'STATES_CONFIG_PATH',
  'DEVICES_CONFIG_PATH',
  'ACTION_CATALOG_PATH',
  'CONFLICT_TYPES_PATH',
  # Prompt config
  'PROMPT_FLEX',
  'PROMPT_CON',
  'DEFAULT_PROMPT_FLEX_MODE',
  'DEFAULT_PROMPT_CON_MODE',
]
