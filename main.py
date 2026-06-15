#!/usr/bin/env python3
"""
CILA-IoT - Constraint-aware Intent-preserving LLM-based Adjustment Framework

This is the main entry point for the CILA-IoT system.
It initializes the 3-phase multi-agent pipeline and starts the interactive interface.

Features:
    - Phase 1: Understanding (要求理解)
    - Phase 2: Constraint Reasoning (制約評価)
    - Phase 3: Optimization (最適化)

Usage:
    python main.py              # Start interactive mode
    python main.py --help       # Show help
"""
import sys
import os

# Ensure the project root is in the Python path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.cila.interface.run_main import run


if __name__ == "__main__":
    run()

