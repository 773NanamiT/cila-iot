#!/usr/bin/env python
"""
s003シナリオの詳細デバッグ
"""

import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cila.agent.orchestration.pipeline import CILAPipeline
from src.cila.utils.io.yaml_loader import load_yaml_file


def test_debug_s003_scenario_runs():
    scenario_dir = PROJECT_ROOT.parent / "ev" / "evaluation_scenarios" / "auto_scenarios_sets" / "s003"
    if not scenario_dir.exists():
        pytest.skip("s003 scenario not found in ev/evaluation_scenarios")

    scenario_yaml = load_yaml_file(scenario_dir / "scenario.yaml")
    user_request = load_yaml_file(scenario_dir / "user_request.yaml")
    env_yaml = load_yaml_file(scenario_dir / "env.yaml")
    devices_yaml = load_yaml_file(scenario_dir / "devices.yaml")

    test_command = user_request.get("UserCommands", [""])[0]
    env_context = {
        "devices": devices_yaml,
        "state": env_yaml,
        "constraints": {},
        "user_preferences": {},
    }

    pipeline = CILAPipeline()
    result = pipeline.execute(
        user_command=test_command,
        env=env_context,
        scenario_dir=str(scenario_dir),
    )

    assert result is not None
    assert hasattr(result, "success")
